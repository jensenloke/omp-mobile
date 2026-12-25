from pathlib import Path
import numpy as np,json
import sys
p=Path('active/local' if '--local' in sys.argv else 'active')
s=json.load(open(p/'speed.json'))
R=json.load(open(p/'scores.json'))[:320]
t={k:np.array(v) for k,v in s['times'].items()}
masks={k:np.array([r['checked'][k] for r in R]) for k in t}
data={}
for key,vs in t.items():
 assert len(vs)==320 and min(vs)>0 and np.isfinite(vs).all()
 a=data[key]={}
 for name,sel in [('all',np.ones(320,bool)),('reviewed',masks[key]),('other',~masks[key]),('matched',masks['previous']&masks['updated'])]:
  a[name]=dict(n=int(sel.sum()))
  if sel.any():
   delta=(vs-t['previous'])[sel]
   a[name].update(median=float(np.median(vs[sel])),mean=float(vs[sel].mean()),p95=float(np.percentile(vs[sel],95)),pairedMedianDelta=float(np.median(delta)))
 print(key,a['reviewed']['n'],a['all'])
if s['temperatures']:print('Battery Celsius',min(s['temperatures']),max(s['temperatures']))
(p/'timing.json').write_text(json.dumps(data,indent=2))
