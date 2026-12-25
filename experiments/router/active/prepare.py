import json,random,itertools
from pathlib import Path
p=Path('active')
def read(n):return json.load(open(n+'.json'))
def put(n,x):(p/(n+'.json')).write_text(json.dumps(x))
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery charge level','percent remaining','remaining battery percent'],['charging status','charging state','battery charging status','charge status'],['plugged-in status','charger connection status','external power source','plug connection'],['battery health','battery condition','battery health rating','battery health status'],['battery temperature','temperature of my battery','battery temp','battery temperature in degrees'],['available storage','free space','unused disk space','free internal storage'],['used storage','occupied space','used disk space','storage in use'],['total storage capacity','full disk size','total space','storage capacity']]
meta=read('selective/initial')
r=random.Random(3928)
stage={d['q']:d for d in read('suffice/train')}
review={d['q']:d for d in read('whole/train')}
extra={}
def add(q,i,j,f):
 roles=''.join('R' if z==f else 'X' if z in (i,j) else 'A' for z in range(8))
 positive=f is not None
 y=[0 if positive else 1,0 if (f if positive else i)<5 else 2,meta['labels'][2].index(fields[f]) if positive else 2,1,1,1,int(positive)]
 stage[q]=dict(q=q,y=y,kind=1 if positive else 3)
 extra[q]=dict(q=q,roles=roles,partial=False)
for line in (p/'pairs.txt').read_text().splitlines():
 start,*ends=line.split('|')
 for i,j in itertools.permutations(range(8),2):
  x,y=r.choice(names[i]),r.choice(names[j])
  for t,f in zip(ends,[i,j,None],strict=True):add((start+t).replace('X',x).replace('Y',y),i,j,f)
for line in (p/'singles.txt').read_text().splitlines():
 start,*ends=line.split('|')
 for i in range(8):
  for x in names[i]:
   for t,f in zip(ends,[i,None],strict=True):add((start+t).replace('X',x),i,None,f)
a=list(stage.values())
print(len(a),len(extra),len(set(review)|set(extra)),[sum(d['kind']==i for d in a) for i in range(4)])
put('a/train',a);put('a/labels',[d['y']+[d['kind']] for d in a]);put('extra',list(extra.values()))
