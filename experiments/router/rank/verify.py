import json,collections
from pathlib import Path
p=Path('rank')
def get(k):return json.loads((p/(k+'.json')).read_text())
L=get('locked');Y=get('train');T=Y[8870:]
assert len(T)==2652*4
for i in range(0,len(T),4):
 a,b,c,d=T[i:i+4]
 assert a['field']!=b['field'] and a['tool']==b['tool'] and a['decision']==b['decision']=='read' and c['decision']==d['decision']=='defer'
 assert a['q']!=b['q'] and sorted(a['q'])==sorted(b['q'])
for k in ['ranker', 'nonece', 'ranker2', 'nonece2']:
 r=get(k+'/run');assert r['device']=='NVIDIA GB10' and r['epochs']==6 and len(r['deltas'])==6 and min(r['deltas'])>0
 assert L[k]==L['focus']==L['div4']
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
