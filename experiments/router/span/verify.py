import json,collections
from pathlib import Path
p=Path('span')
def get(k):return json.loads((p/(k+'.json')).read_text())
L=get('locked');Y=get('train');T=Y[8870:]
assert len(T)==2652*4
for i in range(0,len(T),4):
 a,b,c,d=T[i:i+4]
 assert a['field']!=b['field'] and a['tool']==b['tool'] and a['decision']==b['decision']=='read' and c['decision']==d['decision']=='defer'
 assert a['q']!=b['q'] and sorted(a['q'])==sorted(b['q'])
for k in ['tagged', 'controlspan', 'tagged2', 'controlspan2']:
 r=get(k+'/run');assert r['device']=='NVIDIA GB10' and r['epochs']==6 and len(r['deltas'])==6 and min(r['deltas'])>0
 assert L[k]==L['focus']==L['div4']
D=get('test')
assert len(set(d['q'] for d in D))==len(D) and max(d['near'] for d in D)<.85
sets=collections.defaultdict(list)
for d in D:sets[d['set']].append(d)
for group in sets.values():
 x=sorted(group,key=lambda d:d['slot'])
 if x[0]['kind']=='free':continue
 a,b,c,d=x
 if a['kind']=='flip':
  assert sorted(a['q'])==sorted(b['q']) and sorted(c['q'])==sorted(d['q'])
  assert a['field']==d['field']!=b['field']==c['field']
  assert len({v['label'] for v in x})==1
 else:
  assert a['field']==b['field'] and c['field']==d['field']==None
print('Verified training receipts, policies and held-out group structure')
