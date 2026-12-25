import json,random,itertools
from pathlib import Path
p=Path('revision')
def read(n):return json.load(open(n+'.json'))
def put(n,x):(p/(n+'.json')).write_text(json.dumps(x))
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery charge level','percent remaining','remaining battery percent'],['charging status','charging state','battery charging status','charge status'],['plugged-in status','charger connection status','external power source','plug connection'],['battery health','battery condition','battery health rating','battery health status'],['battery temperature','temperature of my battery','battery temp','battery temperature in degrees'],['available storage','free space','unused disk space','free internal storage'],['used storage','occupied space','used disk space','storage in use'],['total storage capacity','full disk size','total space','storage capacity']]

r=random.Random(310)
old=read('rank/train');extra=read('cancel/train')[len(read('candidate/train')):]
meta=read('selective/initial');rows=[]
def append(d,kind):
 y=[ls.index(d[k]) if d.get(k) in ls else -100 for k,ls in zip(meta['tasks'],meta['labels'])]
 if y[6]==0:y[2]=2
 assert y[2]>=0 and y[6]>=0
 rows.append(dict(q=d['q'],y=y,kind=kind))
for d in old[:4743]+old[5062:8870]:
 append(d,1 if d['steps']=='multi' else 0)
for d in r.sample(old[8870:],3200):append(d,1)
def revised(q,field,tool):
 append(dict(q=q,tool=tool,field=field,act='ask' if field else 'deny',target='phone',time='now',steps='single',decision='read' if field else 'defer'),2)
for d in extra:
 v=d['roles'];assert v.count('R')<=1
 revised(d['q'],fields[v.index('R')] if 'R' in v else None,'battery' if any(z!='A' for z in v[:5]) else 'storage')
for line in (p/'extra.txt').read_text().splitlines():
 for a,b in [*itertools.permutations(range(5),2),*itertools.permutations(range(5,8),2)]:
  u,v=r.choice(names[a]),r.choice(names[b])
  for t,f in zip(line.split('|'),[fields[a],fields[b],None],strict=True):
   revised(t.replace('X',u).replace('Y',v),f,'battery' if a<5 else 'storage')
# Prefer the explicit final-intent label for any repeated generated question.
rows=list({d['q']:d for d in rows}.values())
print('rows',len(rows),[sum(d['kind']==j for d in rows) for j in range(3)])
put('train',rows);put('labels',[d['y']+[d['kind']] for d in rows])
