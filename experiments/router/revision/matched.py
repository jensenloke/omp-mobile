from pathlib import Path
import json,numpy as np
p=Path('revision')
def read(n):return json.loads((p/(n+'.json')).read_text())
rows=read('scores');D=read('test');speed=read('speed')
for k in ('previous','updated','updated2','frozen'):
 print(k)
 for kind in ('switch','restore','keep','cancel','withdraw','steady','clean','typo','guard'):
  ids=[i for i,x in enumerate(D) if x['kind']==kind]
  truth=lambda i:D[i]['label']+'.'+D[i]['field'] if D[i]['field'] else 'pass'
  ok=lambda i,key:rows[i]['d'][key]==truth(i)
  print(kind,sum(ok(i,k) for i in ids),'gained',sum(ok(i,k) and not ok(i,'previous') for i in ids),'lost',sum(not ok(i,k) and ok(i,'previous') for i in ids))
print('Matched warm runs, milliseconds')
for k,t in speed['times'].items():
 diff=np.array(t)-speed['times']['previous']
 print(k,'mean',np.mean(t),'paired median change',np.median(diff),'checks',sum(r['checked'][k] for r in rows[:320]))
