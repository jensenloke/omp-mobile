from pathlib import Path
import numpy as np,json
p=Path('whole')
s=json.load(open(p/'speed.json'))
R=json.load(open(p/'scores.json'))
t={k:np.array(v) for k,v in s['times'].items()}
mask=np.array([r['checked']['agree'] for r in R[:320]])
assert all(r['checked'][k]==r['checked']['agree'] for k in ('previous','oldStrict','updated','updated2','strict') for r in R)
assert 0<mask.sum()<320
data={}
for key,vs in t.items():
 assert len(vs)==320 and min(vs)>0 and np.isfinite(vs).all()
 a=data[key]={}
 for name,sel in [('all',np.ones(320,bool)),('reviewed',mask),('bypass',~mask)]:
  delta=(vs-t['previous'])[sel]
  a[name]=dict(n=int(sel.sum()),median=float(np.median(vs[sel])),mean=float(vs[sel].mean()),p95=float(np.percentile(vs[sel],95)),pairedMedianDelta=float(np.median(delta)))
 print(key,*(round(a[name]['median'],2) for name in a),'paired',round(a['reviewed']['pairedMedianDelta'],2))
print('Matched reviewed prompts',mask.sum(),'battery Celsius',min(s['temperatures']),max(s['temperatures']))
(p/'timing.json').write_text(json.dumps(data,indent=2))
