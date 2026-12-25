from pathlib import Path
import sys,json,csv,collections
import numpy as np
from scipy.stats import binomtest
sys.path.insert(0,'selective')
from metrics import scores,read
p=Path('natural')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('labels');L=read('locked');n=len(D)
assert [x['q'] for x in D]==get('inputs')
assert len(set(''.join(t for t in x['q'].lower() if t.isalnum()) for x in D))==n
assert len({x['author'] for x in D if x['src']=='android'})==437
groups=['phone','search','android','wild','overlap']
def group(x):
 if x['subset']=='overlap':return 'overlap'
 return 'search' if x['src'] in ['ms','orcas'] else x['src']
G=np.array(list(map(group,D)));neg=np.array([x['label']=='pass' for x in D])
models={};out={};choices={}
def interval(a,b):
 if not b:return None
 return list(binomtest(int(a),int(b)).proportion_ci())
def add(k,rows,t):
 assert len(rows)==n==len(t)
 y=[]
 for (route,f,*_),x in zip(rows,D):
  assert route in ['pass','battery','storage','other'],(k,route)
  if route=='pass':v='defer' if x['label']=='pass' else 'miss'
  elif x['label']=='pass':v='false'
  elif route!=x['label'] or (f and x['field']!=f):v='wrong'
  else:v='hit'
  y.append(v)
 choices[k]=['pass' if r[0]=='pass' else r[0]+('.'+r[1] if r[1] else '') for r in rows]
 out[k]=np.array(y)
 m=models[k]=dict(lat=np.percentile(t,[50,95,99]).tolist())
 for g in groups:
  mask=G==g
  v=m[g]={s:int(((out[k]==s)&mask).sum()) for s in ['hit','miss','wrong','false','defer']}
  v['eligible']=int((mask&~neg).sum());v['negative']=int((mask&neg).sum())
  v['hit95']=interval(v['hit'],v['eligible']);v['false95']=interval(v['false'],v['negative'])
 print(k,*[str(m[g]['hit'])+'/'+str(m[g]['false'])+'/'+str(m[g]['wrong']) for g in groups],np.round(m['lat'],2))
for k,c in L.items():
 r=get(k);rows=r['rows'];a=scores([x[2:] for x in rows],D,c)
 pred=np.where(a['gate']&(a['score']>=c['cut']),a['tool'],'pass')
 assert all(x[0]==t and (t=='pass' or x[1]==f) for x,t,f in zip(rows,pred,a['field']))
 add(k,rows,r['meta']['lat'])
for j in range(5):
 if not (p/f'older{j}.json').exists():continue
 r=get('older'+str(j))
 for k in r[0]:add(k,[x[k] for x in r],[x[k][2] for x in r])
tests=[]
for k in ('cost4','div4'):
 for g,v in [('phone','hit'),('android','false')]:
  x=(G==g)&(out[k]==v);y=(G==g)&(out['prior']==v)
  a=int((x&~y).sum());b=int((~x&y).sum())
  tests.append(dict(k=k,g=g,candidate_only=a,prior_only=b,p=binomtest(a,a+b).pvalue if a+b else 1.))
prev=0
for j,z in enumerate(sorted(tests,key=lambda z:z['p'])):
 prev=z['holm']=max(prev,min(1,z['p']*(4-j)))
print(tests)
for i,x in enumerate(D):
 if G[i]!='overlap' and (x['field'] or any(out[k][i] in ['false','wrong'] for k in ('cost4','div4','prior','contrast'))):
  print(G[i],x['q'][:80],*[choices[k][i] for k in ('prior','contrast','cost4','div4')])
if len(models)!=21:sys.exit('pending legacy')
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['population','source','id','question','expected',*models])
 for i,x in enumerate(D):w.writerow([G[i],x['src'],x['id'],x['q'],x['field'] or 'pass',*[choices[k][i] for k in models]])
(p/'summary.json').write_text(json.dumps(dict(models=models,tests=tests),indent=2))
(p/'choices.json').write_text(json.dumps(choices))
