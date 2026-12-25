from pathlib import Path
import sys,json,csv,collections
import numpy as np
sys.path.insert(0,'selective')
from metrics import scores
p=Path('candidate')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('test');N=len(D);L=get('locked');M={};C={};V={};R={}
assert [x['q'] for x in D]==get('inputs') and len(set(get('inputs')))==N
kinds=['neither','flip','clean','typo','defer','deferTypo','free']
kind=np.array([x['kind'] for x in D]);neg=np.array([x['label']=='pass' for x in D]);g=np.array([x['frame'] for x in D])
sets=collections.defaultdict(dict)
for i,x in enumerate(D):
 if x['kind'] in ['flip','neither']:sets[x['set']][x['slot']]=i
quads=np.array([[a[j] for j in range(4)] for a in sets.values()])
trios=np.array([[a[j],a[j+2],a[j+4]] for a in sets.values() for j in (0,1)])
assert len(trios)==384 and (kind[trios[:,2]]=='neither').all()
def success(v):return v[trios[:,:2],0].prod(1)*(1-v[trios[:,2],3])
pairs=quads.reshape(-1,2);cue=quads[:,[0,2,1,3]].reshape(-1,2)
for a,b,c,d in quads:
 assert D[a]['field']==D[d]['field']!=D[b]['field']==D[c]['field'] and D[a]['label']==D[b]['label']
def count(z):return int(np.sum(z))
def add(k,rows,t,sc=None):
 assert len(rows)==N==len(t)
 assert all(x[0] in ('pass','other','battery','storage') for x in rows)
 toolonly=k in ['regex','hybrid','strict','tfidf','mini','policy']
 use=np.array([x[0]!='pass' for x in rows])
 correct=np.array([a==x['label'] and f==x['field'] and f is not None for x,(a,f,*_) in zip(D,rows)])
 C[k]=[a if a=='pass' or not f else a+'.'+f for a,f,*_ in rows]
 hit=use&correct;err=use&~neg&~correct;false=use&neg
 v=V[k]=np.stack([hit,false,err,use],1).astype(int)
 by={s:v[kind==s].sum(0).tolist() for s in kinds}
 m=M[k]=dict(by=by,lat=np.percentile(t,[50,95,99]).tolist(),toolonly=toolonly,
  pairs=count(hit[pairs].all(1)),cues=count(hit[cue].all(1)),complete=count(hit[quads].all(1)),
  wrong=count(err&(kind=='flip')),false=count(false&np.isin(kind,['defer','deferTypo'])))
 m['trios']=None if toolonly else count(success(v))
 if toolonly:
  for key in ['pairs','cues','complete','wrong']:m[key]=None
  for x in by.values():x[0]=x[2]=None
 if sc is not None:
  fields=np.array(json.load(open('selective/initial.json'))['labels'][2])
  f=fields[np.argmax(np.array(rows,dtype=object)[:,10:19].astype(float),1)]
  if 'roleChoice' in sc:f=sc['roleChoice']
  assert all(a=='pass' or b==c for (a,b,*_),c in zip(rows,f))
  ok=np.array([x['field']==v for x,v in zip(D,f)])
  none=f=='none'
  m['rank']=dict(neither=count(none& (kind=='neither')),declined=count(none&(kind=='flip')),trios=count(ok[trios[:,:2]].all(1)&none[trios[:,2]]))

  R[k]=f.tolist()
  m['raw']=dict(pairs=count(ok[pairs].all(1)),same=count(f[pairs[:,0]]==f[pairs[:,1]]),cues=count(ok[cue].all(1)),complete=count(ok[quads].all(1)),hits=count(ok&(kind=='flip')),rejected=count(ok&(kind=='flip')&~use))
 print(k,m['pairs'],m['cues'],m['complete'],by['flip'],m['false'],by['free'],round(m['lat'][0],2),m.get('raw',{}).get('same'))
for k,c in L.items():
 filename='fieldsResult' if k=='fields' else k
 if '--preview' in sys.argv and not (p/(filename+'.json')).exists():continue
 r=get(filename);rows=r['rows'];a=scores([x[2:] for x in rows],D,c)
 pred=np.where(a['gate']&(a['score']>=c['cut']),a['tool'],'pass')
 if r.get('roles'):
  from scipy.special import softmax
  prob=softmax(np.asarray(r['roles']).reshape(-1,8,4),axis=2)[:,:,0]
  pick=prob.argmax(1);allow=(prob.max(1)>=.8)&((prob>=.2).sum(1)==1)
  tool=np.where(pick<5,'battery','storage')
  pred=np.where((pred==tool)&allow,tool,'pass')
  a['field']=np.asarray(get('fields'))[pick]
  a['roleChoice']=np.where(allow,a['field'],'none')
 assert all(x[0]==t and x[1]==f for x,t,f in zip(rows,pred,a['field']))
 add(k,rows,r['meta']['lat'],a)
if '--preview' not in sys.argv:
 for j in range(5):
  r=get('older'+str(j))
  for k in r[0]:add(k,[x[k] for x in r],[x[k][2] for x in r])
 assert len(M)==45
rng=np.random.default_rng(981)
def boot(index,z):
 groups=np.unique(index)
 B=np.stack([z[index==i].sum(0) for i in groups])
 n=np.array([count(index==i) for i in groups])
 w=rng.multinomial(len(groups),[1/len(groups)]*len(groups),size=10000)
 pct=100*(w@B)/(w@n)
 return [float(100*z.mean()),*np.percentile(pct,[2.5/3,100-2.5/3]).tolist()]
for k,b in [('cross','jointrole'),('cross2','jointrole2'),('cross','ranker'),('cross2','ranker'),('cross','tagged'),('jointrole','ranker')]:
 if k not in M or b not in M:continue
 a=V[k];z=V[b];f=kind=='flip';h=kind=='neither'
 r=dict(success=boot(g[trios[:,0]],success(a)-success(z)),wrong=boot(g[f],a[f,2]-z[f,2]),false=boot(g[h],a[h,1]-z[h,1]))
 M[k].setdefault('vs',{})[b]=r;print(k,b,r)
if '--preview' in sys.argv:quit()
for k,d in [('summary',M),('choices',C),('forced',R)]: (p/(k+'.json')).write_text(json.dumps(d,indent=2 if k=='summary' else None))
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['set','kind','slot','question','expected',*M])
 for i in sorted(range(N),key=lambda i:(D[i]['set'],D[i]['slot'])):
  x=D[i];w.writerow([x['set'],x['kind'],x['slot'],x['q'],x['field'] or 'pass',*[C[k][i] for k in M]])
