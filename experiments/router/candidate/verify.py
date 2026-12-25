import json,collections
from pathlib import Path
p=Path('candidate')
def get(k):return json.loads((p/(k+'.json')).read_text())
L=get('locked');Y=get('train')
assert len(Y)==6832 and len({r['q'] for r in Y})==6832
for k in ['cross','jointrole','cross2','jointrole2']:
 r=get(k+'/run');assert r['device']=='NVIDIA GB10' and r['epochs']==5 and min(r['deltas'])>0
 assert L[k]==L['ranker']
D=get('test')
assert len(set(d['q'] for d in D))==len(D) and max(d['near'] for d in D)<.85
sets=collections.defaultdict(list)
for d in D:sets[d['set']].append(d)
for group in sets.values():
 x=sorted(group,key=lambda d:d['slot'])
 if x[0]['kind']=='free':continue
 a,b,c,d=x[:4]
 if a['kind']=='flip':
  assert sorted(a['q'])==sorted(b['q']) and sorted(c['q'])==sorted(d['q'])
  assert a['field']==d['field']!=b['field']==c['field']
  assert len({v['label'] for v in x[:4]})==1
  assert len(x)==6 and all(v['kind']=='neither' and v['label']=='pass' for v in x[4:])
  assert sorted(x[4]['q'])==sorted(x[5]['q'])
 else:
  assert a['field']==b['field'] and c['field']==d['field']==None
print('Verified training receipts, policies and held-out group structure')
