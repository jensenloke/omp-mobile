import json,collections
from pathlib import Path
p=Path('candidate')
def read(k):return json.load(open(p/(k+'.json')))
D=read('test');base=read('ranker')['rows'];out={}
for k in ['cross','cross2','jointrole','jointrole2']:
 z=read(k)['rows'];c=collections.defaultdict(collections.Counter)
 for d,a,b in zip(D,base,z):
  if d['kind'] not in ['flip','neither']:continue
  def state(row):
   return 'pass' if row[0]=='pass' else 'unwanted' if d['label']=='pass' else 'correct' if row[:2]==[d['label'],d['field']] else 'wrong'
  c[d['kind']][state(a)+' to '+state(b)]+=1
  assert b[0]=='pass' or b[0]==a[0]
  if a[0]!='pass' and b[0]!='pass' and a[1]!=b[1]:c['changed'][d['kind']]+=1
 out[k]={n:dict(v) for n,v in c.items()}
 print(k,out[k])
(p/'overlap.json').write_text(json.dumps(out,indent=2))
