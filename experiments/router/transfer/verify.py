import json,collections
from pathlib import Path
p=Path('transfer')
def read(n):return json.loads((p/(n+'.json')).read_text())
D=read('test');M=read('summary');C=read('choices')
assert len(M)==25 and len(C)==25
for k,c in C.items():
 groups=collections.defaultdict(list)
 for x,t in zip(D,c,strict=True):
  if x['group']<0:continue
  valid=t==x['label'] or t==x['label']+'.'+str(x['field'])
  groups[x['pair']].append(valid)
 assert len(groups)==320 and all(len(g)==3 for g in groups.values())
 assert sum(all(g) for g in groups.values())==M[k]['complete']
for k in ['expanded','repeat','replicate','simple']:
 assert read('locked')[k]==read('locked')['div4']
 r=read(k+'/run')
 assert r['device']=='NVIDIA GB10' and r['epochs']==4 and len(r['deltas'])==6 and min(r['deltas'])>0
print('Verified all complete triples, policies and training receipts')
