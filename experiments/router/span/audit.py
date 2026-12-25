import json,collections,hashlib
from pathlib import Path
p=Path('span')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');G=read('gold');T=read('train');tags=read('tags');ids=read('ids')
assert len(tags)==len(ids)
assert all(0<a<b<len(ids[i])-1 if x['decision']=='read' else a==b==0 for i,(x,(a,b)) in enumerate(zip(T,tags)) if i>=8870)
assert all(all(x==0 for x in v) for v in tags[:8870])
def norm(q):return ''.join(c for c in q.lower() if c.isalnum())
assert not set(norm(d['q']) for d in D).intersection(norm(d['q']) for d in T)
for d,(a,b),pieces in zip(D,G,read('pieces')):
 if d['kind']!='flip':continue
 assert (a[0]<b[0])==(d['slot']<2)
 assert 0<min(a+b)<max(a+b)<len(pieces)
 assert d['q'][slice(*d['mark'])]!=d['q'][slice(*d['rival'])]
print('Training rows',len(T),'tagged targets',sum(bool(x[0]) for x in tags),'gold targets',sum(bool(x[0][0]) for x in G))
print('Distinct training text',len(set(d['q'] for d in T)),'held out',len(set(d['q'] for d in D)))
print('Independent wording frames',collections.Counter(d['type'] for d in D if d['slot']==0 and d['kind']=='flip' and d['set']%8==0))
print('Near max',max(x['near'] for x in D))
for k in ['tagged','tagged2','controlspan','controlspan2']:
 assert read('locked')[k]==read('locked')['swaploss']
 print(k,(p/k/'tuned.onnx').stat().st_size,read(k+'/run')['seconds'])
