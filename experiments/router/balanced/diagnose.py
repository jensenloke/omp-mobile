import json,collections,sys,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,'selective')
from metrics import scores
p=Path('balanced')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('test');L=get('locked')
ix={}
for i,d in enumerate(D):
 if d['kind']=='contrast':ix.setdefault(d['pair'],[]).append(i)
assert len(ix)==64
out={}
with (p/'reversals.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['model','pair','text','expected','best field','policy result','six heads agree','score','threshold'])
 for k,c in L.items():
  if not (p/(k+'.json')).exists():continue
  rows=get(k)['rows'];a=scores([x[2:] for x in rows],D,c)
  m=collections.Counter()
  for j,ab in ix.items():
   assert len(set(D[i]['field'] for i in ab))==2
   m['same']+=int(a['field'][ab[0]]==a['field'][ab[1]])
   m['both']+=int(all(a['ok'][i] for i in ab))
   for i in ab:
    x=D[i]
    reason='auxiliary gate' if not a['gate'][i] else 'score' if a['score'][i]<c['cut'] else 'correct' if a['ok'][i] else 'wrong'
    m[reason]+=1;m['best correct']+=int(a['ok'][i])
    w.writerow([k,j,x['q'],x['field'],a['field'][i],reason,a['gate'][i],a['score'][i],c['cut']])
  out[k]=dict(m)
  if k in ['focus','fields','expanded','seed2','pairs']:print(k,out[k])
(p/'diagnostics.json').write_text(json.dumps(out,indent=2))
