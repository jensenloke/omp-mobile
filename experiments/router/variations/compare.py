import json,sys,csv,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,'selective')
from metrics import scores,read
p=Path('variations')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('labels');idx=[i for i,x in enumerate(D) if x['kind']=='direct'];Q=get('single')
B=[D[i] for i in idx];m={}
for k in ['cost4','div4']:
 r=get('single-'+k)['rows'];c=read('locked')[k];a=scores([x[2:] for x in r],B,c)
 pred=np.where(a['gate']&(a['score']>=c['cut']),a['tool'],'pass')
 assert len(r)==len(B)==126 and all(x[0]==t and (t=='pass' or x[1]==f) for x,t,f in zip(r,pred,a['field']))
 def result(row,d):
  if row[0]=='pass':return 'miss'
  if row[:2]==[d['label'],d['field']]:return 'hit'
  return 'wrong'
 orig=get(k)['rows']
 m[k]=[(result(orig[i],D[i]),result(y,D[i])) for i,y in zip(idx,r)]
 print(k,collections.Counter(m[k]),sum(t=='hit' for s,t in m[k]))
with (p/'one-letter.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['original','one letter missing','expected','cost4 before','cost4 after','div4 before','div4 after'])
 for j,(d,q) in enumerate(zip(B,Q)):
  w.writerow([d['q'],q,d['field'],*m['cost4'][j],*m['div4'][j]])
