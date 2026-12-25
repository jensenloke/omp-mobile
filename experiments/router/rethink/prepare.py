import json,random,itertools
from pathlib import Path
p=Path('rethink')
def read(n):return json.load(open(n+'.json'))
def put(n,x):(p/(n+'.json')).write_text(json.dumps(x))
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery charge level','percent remaining','remaining battery percent'],['charging status','charging state','battery charging status','charge status'],['plugged-in status','charger connection status','external power source','plug connection'],['battery health','battery condition','battery health rating','battery health status'],['battery temperature','temperature of my battery','battery temp','battery temperature in degrees'],['available storage','free space','unused disk space','free internal storage'],['used storage','occupied space','used disk space','storage in use'],['total storage capacity','full disk size','total space','storage capacity']]
def typo(n,r):
 i=r.choice([i for i in range(1,len(n)-1) if n[i-1:i+2].isalpha() and n[i]!=n[i+1]])
 return r.choice([n[:i]+n[i+1:],n[:i]+n[i+1]+n[i]+n[i+2:],n[:i]+n[i]+n[i:]])


r=random.Random(6103)
base=read('cancel/train')
pool={d['q']:d['roles'] for d in base}
def add(q,a,b=None):
 codes=''.join('R' if i==a else 'X' if i in b else 'A' for i in range(8))
 assert pool.get(q,codes)==codes,q
 pool[q]=codes
for l in (p/'lessons.txt').read_text().splitlines():
 for j,k in [*itertools.permutations(range(5),2),*itertools.permutations(range(5,8),2)]:
  for mode in range(3):
   x,y=r.choice(names[j]),r.choice(names[k])
   if mode==2:y=typo(y,r)
   if mode==1:x=typo(x,r)
   for t,a in zip(l.split('|'),[j,k,None],strict=True):add(t.replace('X',x).replace('Y',y),a,[j,k])
for l in (p/'single.txt').read_text().splitlines():
 for j in range(8):
  for x in names[j]:
   for t,a in zip(l.split('|'),[j,None],strict=True):add(t.replace('X',x),a,[j])
out=[dict(q=q,roles=v) for q,v in pool.items()]
print('base',len(base),'combined',len(out));put('train',out)
