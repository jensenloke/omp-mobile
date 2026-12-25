from pathlib import Path
from collections import Counter
import json,hashlib
p=Path('revision')
def read(n):return json.loads((p/(n+'.json')).read_text())
D,R=read('test'),read('scores')
if (p/'initial').exists():
 for line in (p/'initial/receipt.sha256').read_text().splitlines():
  digest,f=line.split()
  assert hashlib.sha256((p/'initial'/Path(f).name).read_bytes()).hexdigest()==digest
 A,B=read('initial/test'),read('initial/scores')
 assert len(A)==len(B)==len(D)==len(R)
 changed=0
 for a,b,x,y in zip(A,B,D,R):
  if a==x:
   assert b['d']==y['d'] and b['checked']==y['checked']
  else:
   assert x['frame']==8 and x['kind']=='switch'
   assert all(a[k]==x[k] for k in a if k not in ['q','near'])
   changed+=1
 assert changed==16
groups={}
for label,ids in [('all',range(len(D))),('omitFrame8',[i for i,x in enumerate(D) if x['frame']!=8])]:
 result=groups[label]={}
 for name in ('rank','previous','stage','updated','stage2','updated2','frozen'):
  counts=Counter()
  for i in ids:
   d,r=D[i],R[i];k=d['kind'];y=d['label']+'.'+d['field'] if d['field'] else 'pass'
   v=r['d'][name];counts['n']+=1
   if k in ('cancel','withdraw'):
    counts['cancelled']+=1;counts['unwanted']+=int(v!='pass')
   if k=='switch':
    counts['switches']+=1;counts['right']+=int(v==y);counts['wrong']+=int(v!='pass' and v!=y)
    if name in ('updated','updated2'):
     stage='stage' if name=='updated' else 'stage2'
     before=r['d'][stage]
     code=lambda a:'correct' if a==y else 'pass' if a=='pass' else 'wrong'
     counts[code(before)+'_to_'+code(v)]+=1
  result[name]=dict(counts)
 print(label,result['updated'],result['previous'])
(p/'sensitivity.json').write_text(json.dumps(groups,indent=2))
