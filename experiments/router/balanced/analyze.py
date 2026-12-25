from pathlib import Path
import json,sys,csv
import numpy as np
sys.path.insert(0,'selective')
from metrics import scores
p=Path('balanced')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('test');L=get('locked');N=len(D)
assert [d['q'] for d in D]==get('inputs') and len(set(get('inputs')))==N
M={};C={};V={}
kinds=['read','typo','pass','stoptypo','contrast','free']
kset=np.array([x['kind'] for x in D])
G=np.array([x['group'] for x in D])
neg=np.array([x['label']=='pass' for x in D])
groups=np.unique(G[G>=0]);ixs=[np.where(G==g)[0] for g in groups]
sets={}
for i,x in enumerate(D):
 if x['kind']!='free':sets.setdefault(x['pair'],[]).append(i)
for ii in sets.values():assert len(ii)==(2 if kset[ii[0]]=='contrast' else 4)
def add(k,rows,t):
 assert len(rows)==N==len(t)
 assert all(x[0] in ['pass','battery','storage','other'] for x in rows)
 C[k]=[a+'.'+f if f and a!='pass' else a for a,f,*_ in rows]
 use=np.array([a[0]!='pass' for a in rows])
 ok=np.array([d['label']==a and (not f or d['field']==f) for d,(a,f,*_) in zip(D,rows)])
 v=V[k]=np.stack([use&ok,use&neg,use&~neg&~ok],1).astype(int)
 right=(v[:,0]==1)|(neg&~use)
 m=M[k]=dict(main=v[G>=0].sum(0).tolist(),lat=np.percentile(t,[50,95,99]).tolist(),by={s:v[kset==s].sum(0).tolist() for s in kinds})
 for size,key in [(2,'both'),(4,'complete')]:m[key]=sum(int(right[ix].all()) for ix in sets.values() if len(ix)==size)
 m['errors']={s:int(v[np.array([x['type']==s for x in D]),1].sum()) for s in sorted(set(x['type'] for x in D if x['group']>=0))}
 print(k,m['main'],m['by']['typo'],m['by']['stoptypo'][1],m['by']['contrast'],m['both'],m['by']['free'],m['complete'],round(m['lat'][0],2))
for k,c in L.items():
 r=get(k);rows=r['rows'];a=scores([x[2:] for x in rows],D,c)
 pred=np.where(a['gate']&(a['score']>=c['cut']),a['tool'],'pass')
 assert all(x[0]==t and (t=='pass' or x[1]==f) for x,t,f in zip(rows,pred,a['field']))
 add(k,rows,r['meta']['lat'])
for j in range(5):
 r=get('older'+str(j))
 for k in r[0]:add(k,[x[k] for x in r],[x[k][2] for x in r])
assert len(M)==29
w=np.random.default_rng(851).multinomial(len(groups),[1/len(groups)]*len(groups),size=10000)
for k,v in V.items():
 M[k]['vs']={}
 for b in ['expanded','pairs','fields','div4','cost4']:
  for ty in ['typo','read']:
   ix=[ii[np.isin(kset[ii],[ty,'stoptypo' if ty=='typo' else 'pass'])] for ii in ixs]
   den=np.array([len(i)//2 for i in ix]);z=np.array([(v[i]-V[b][i]).sum(0) for i in ix])
   M[k]['vs'][b+'_'+ty]=dict(delta=(100*z.sum(0)/den.sum()).tolist(),ci=np.percentile(100*(w@z)/(w@den)[:,None],[2.5/3,100-2.5/3],axis=0).T.tolist())
print('primary',M['focus']['vs']['expanded_typo'])
(p/'summary.json').write_text(json.dumps(M,indent=2));(p/'choices.json').write_text(json.dumps(C))
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['set','type','kind','question','expected',*M])
 for i in sorted(range(N),key=lambda i:(D[i]['pair'],kinds.index(D[i]['kind']))):
  x=D[i];w.writerow([x['pair'],x['type'],x['kind'],x['q'],x['field'] or 'pass',*[C[k][i] for k in M]])
