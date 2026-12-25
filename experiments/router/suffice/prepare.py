import json,random,itertools
from pathlib import Path
p=Path('suffice')
def read(n):return json.load(open(n+'.json'))
def put(n,x):(p/(n+'.json')).write_text(json.dumps(x))
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery charge level','percent remaining','remaining battery percent'],['charging status','charging state','battery charging status','charge status'],['plugged-in status','charger connection status','external power source','plug connection'],['battery health','battery condition','battery health rating','battery health status'],['battery temperature','temperature of my battery','battery temp','battery temperature in degrees'],['available storage','free space','unused disk space','free internal storage'],['used storage','occupied space','used disk space','storage in use'],['total storage capacity','full disk size','total space','storage capacity']]
meta=read('selective/initial')
rows={}
for d in read('revision/train'):
 y=d['y']
 rows[d['q']]=dict(d,kind=2 if y[6]==0 else int(d['kind']!=0))
def add(q,roles,more=False):
 ok=roles.count('R')==1 and not more
 i=roles.index('R')
 tool='battery' if i<5 else 'storage'
 y=[0,0 if tool=='battery' else 2,meta['labels'][2].index(fields[i]) if ok else 2,1,1,int(ok),int(ok)]
 if not ok and 'R' in roles[:5] and 'R' in roles[5:]:y[1]=1
 rows[q]=dict(q=q,y=y,kind=2 if not ok else int('M' in roles or 'X' in roles))
for d in read('whole/extra'):add(d['q'],d['roles'],d['partial'])
r=random.Random(179)
for line in (p/'lessons.txt').read_text().splitlines():
 for j,k in itertools.permutations(range(8),2):
  x,y=r.choice(names[j]),r.choice(names[k])
  for t,c in zip(line.split('|'),'RXM',strict=True):
   add(t.replace('X',x).replace('Y',y),''.join('R' if i==j else c if i==k else 'A' for i in range(8)))
a=list(rows.values())
print(len(a),[sum(d['kind']==i for d in a) for i in range(3)])
put('train',a);put('labels',[d['y']+[d['kind']] for d in a])
