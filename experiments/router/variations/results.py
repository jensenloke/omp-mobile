import sys,json,csv,collections,html
from pathlib import Path
import numpy as np
sys.path.insert(0,'selective')
from metrics import read,scores
p=Path('variations')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('labels');N=len(D);L=read('locked')
assert len(set(get('inputs')))==N and [x['q'] for x in D]==get('inputs')
kinds=['direct','typo','speech','brief','multiple','other device','past','instructions']
indices={s:{x['group']:i for i,x in enumerate(D) if x['kind']==s} for s in kinds}
g=set.intersection(*(set(indices[s]) for s in kinds[:4]))
print(N,[len(indices[s]) for s in kinds],len(g))
models={};dec={}
def add(k,r,t):
 assert len(r)==N==len(t)
 out=[];dec[k]=[]
 for x,(a,b,*_) in zip(D,r):
  assert a in ['battery','storage','other','pass']
  dec[k].append(a if a=='pass' or not b else a+'.'+b)
  if x['label']=='pass':out.append('pass' if a=='pass' else 'false')
  elif a=='pass':out.append('miss')
  elif a==x['label'] and (not b or b==x['field']):out.append('hit')
  else:out.append('wrong')
 m=models[k]={s:out.count(s) for s in ['hit','wrong','miss','false','pass']}
 m['rates']=[sum(out[i] in ('hit','false') for i in indices[s].values()) for s in kinds]
 m['lat']=np.percentile(t,[50,95,99]).tolist()
 m['consistent']=sum(all(out[indices[s][j]]=='hit' for s in kinds[:4]) for j in g)
 m['pairs']={}
 for s in kinds[1:4]:
  paired=set(indices['direct'])&set(indices[s])
  m['pairs'][s]=dict(collections.Counter(out[indices['direct'][j]]+' to '+out[indices[s][j]] for j in paired))
 print(k,m['hit'],m['wrong'],m['false'],m['rates'],m['consistent'],round(m['lat'][0],2))
for k,c in L.items():
 if not (p/(k+'.json')).exists():continue
 r=get(k);rows=r['rows'];a=scores([x[2:] for x in rows],D,c)
 pred=np.where(a['gate']&(a['score']>=c['cut']),a['tool'],'pass')
 assert all(x[0]==t and (t=='pass' or x[1]==f) for x,t,f in zip(rows,pred,a['field']))
 add(k,rows,r['meta']['lat'])
for j in range(5):
 if not (p/f'older{j}.json').exists():continue
 r=get('older'+str(j))
 for k in r[0]:add(k,[x[k] for x in r],[x[k][2] for x in r])
if len(models)<21:quit()
(p/'summary.json').write_text(json.dumps(models,indent=2))
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['family','style','question','expected',*models])
 for i in sorted(range(N),key=lambda i:(D[i]['group'],kinds.index(D[i]['kind']))):
  x=D[i];w.writerow([x['group'],x['kind'],x['q'],x['field'] or 'pass',*[dec[k][i] for k in models]])
(p/'choices.json').write_text(json.dumps(dec))
