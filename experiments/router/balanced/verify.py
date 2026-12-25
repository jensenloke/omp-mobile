from pathlib import Path
import json,collections
p=Path('balanced')
def get(k):return json.loads((p/(k+'.json')).read_text())
b=get('train')[5062:];labels=collections.defaultdict(set)
for x in b:labels[x['q']].add((x['label'],x['field']))
assert all(len(x)==1 for x in labels.values())
assert set(collections.Counter(x['field'] for x in b[::4]).values())=={119}
for i in range(0,len(b),4):
 a=b[i:i+4];assert [x['decision'] for x in a]==['read','read','defer','defer'] and len(set(x['field'] for x in a))==1
 assert a[0]['q']!=a[1]['q'] and a[2]['q']!=a[3]['q']
for k in ['focus','fields','seed2','pairs']:
 r=get(k+'/run');assert r['device']=='NVIDIA GB10' and r['epochs']==4 and min(r['deltas'])>0 and len(r['deltas'])==6
 assert get('locked')[k]==get('locked')['div4']
print(len(b)//4,'training sets verified')
D=get('test')
for i in set(x['pair'] for x in D if x['kind']!='free'):
 a=[x for x in D if x['pair']==i]
 if a[0]['kind']=='contrast':
  assert len(a)==2 and len({x['field'] for x in a})==2
 else:
  assert len(a)==4 and {x['kind'] for x in a}=={'read','typo','pass','stoptypo'} and len(set(x['field'] for x in a))==2
print(len(D),'test prompts verified')
