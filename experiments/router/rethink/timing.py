from pathlib import Path
import numpy as np,json
p=Path('rethink')
s=json.load(open(p/'speed.json'))
R=json.load(open(p/'scores.json'))
t=s['times']
for key,vs in t.items():
 assert len(vs)==320 and min(vs)>0 and np.isfinite(vs).all()
 delta=np.asarray(vs)-t['previous']
 print(key,'mean, paired median ms',np.mean(vs),np.median(delta),'checks',sum(r['checked'][key] for r in R[:320]))
for r in R:
 assert r['checked']['updated']==r['checked']['previous']==r['checked']['updated2']
 for a,b in [('updated','agree'),('updated2','agree2')]:
  assert r['d'][b]==(r['d'][a] if r['d'][a]==r['d']['stage'] else 'pass')
print('Battery min and max Celsius',min(s['temperatures']),max(s['temperatures']))
