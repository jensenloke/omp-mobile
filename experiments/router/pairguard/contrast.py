from pathlib import Path
import json,sys,numpy as np
p=Path('pairguard')
out=p/'local' if '--local' in sys.argv else p
rows=json.loads((out/'scores.json').read_text());D=json.loads((p/'test.json').read_text())
assert len(rows)==len(D)==2112
keys=['updated','control','guard','guard2']
for r in rows:
 assert len({r['actions'][k] for k in keys})==1
 assert r['checked']['updated'] or len({r['d'][k] for k in keys})==1
expected=np.array([d['label']+'.'+d['field'] if d['field'] else 'pass' for d in D])
pred=lambda k:np.array([r['d'][k] for r in rows])
proposal=pred('proposer');review=np.array([r['checked']['updated'] for r in rows])
assert not ((proposal=='pass')&review).any()
tests={'valid':review&(proposal==expected),'wrong':review&(proposal!=expected)&(expected!='pass'),'insufficient':review&(expected=='pass')}
results={}
for k in keys:
 v=pred(k); assert ((v=='pass')|(v==proposal)).all()
 results[k]={g:[int(((v!='pass')&m).sum()),int(m.sum())] for g,m in tests.items()}
 results[k]['correct']=int(((v==expected)&(v!='pass')).sum())
 results[k]['wrongFields']=int(((v!=expected)&(expected!='pass')&(v!='pass')).sum())
 print(k,results[k])
rng=np.random.default_rng(33)
for a,b in [('guard','updated'),('guard2','updated'),('control','updated'),('guard','control')]:
 stats=results[a+'-'+b]={}
 for name in ['correct','wrong']:
  def hits(k):
   v=pred(k)
   return ((expected!='pass')&(v!='pass')&((v==expected) if name=='correct' else (v!=expected))).astype(int)
  delta=hits(a)-hits(b)
  blocks={}
  for d,x in zip(D,delta):
   if not d['field']:continue
   frame=blocks.setdefault((d['frame']//100,d['frame']),[0,0]);frame[0]+=x;frame[1]+=1
  boot=np.zeros(10000)
  for family in sorted(set(i for i,j in blocks)):
   values=[x for (i,j),(x,n) in blocks.items() if i==family]
   boot+=rng.choice(values,(10000,len(values))).sum(1)
  stats[name]=[int(delta.sum()),*np.percentile(boot,[2.5,97.5]).tolist()]
 print(a,b,stats)
(out/'contrast.json').write_text(json.dumps(results,indent=2))
