import json,random,itertools
from pathlib import Path
p=Path('whole')
def read(n):return json.load(open(n+'.json'))
def put(n,x):(p/(n+'.json')).write_text(json.dumps(x))
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery charge level','percent remaining','remaining battery percent'],['charging status','charging state','battery charging status','charge status'],['plugged-in status','charger connection status','external power source','plug connection'],['battery health','battery condition','battery health rating','battery health status'],['battery temperature','temperature of my battery','battery temp','battery temperature in degrees'],['available storage','free space','unused disk space','free internal storage'],['used storage','occupied space','used disk space','storage in use'],['total storage capacity','full disk size','total space','storage capacity']]
rng=random.Random(221)
seen={d['q'] for d in read('reviewer/train')}
rows=[]
def add(q,i,j,role,partial=False):
 if q in seen:return
 seen.add(q)
 rows.append(dict(q=q,roles=''.join('R' if a==i else role if a==j else 'A' for a in range(8)),partial=partial))
for line in (p/'lessons.txt').read_text().splitlines():
 for i,j in itertools.permutations(range(8),2):
  x,y=rng.choice(names[i]),rng.choice(names[j])
  for temp,code in zip(line.split('|'),'RXM',strict=True):
   add(temp.replace('X',x).replace('Y',y),i,j,code)
for line in (p/'extra.txt').read_text().splitlines():
 for i in range(8):
  for x in names[i]:
   for temp,partial in zip(line.split('|'),[True,False],strict=True):
    add(temp.replace('X',x),i,None,'A',partial)
print(len(rows));put('extra',rows)
