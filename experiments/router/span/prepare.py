import json,random,itertools
from pathlib import Path
p=Path('span')
def read(n):return json.load(open(n+'.json'))
def put(n,x):(p/(n+'.json')).write_text(json.dumps(x))
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery charge level','percent remaining','remaining battery percent'],['charging status','charging state','battery charging status','charge status'],['plugged-in status','charger connection status','external power source','plug connection'],['battery health','battery condition','battery health rating','battery health status'],['battery temperature','temperature of my battery','battery temp','battery temperature in degrees'],['available storage','free space','unused disk space','free internal storage'],['used storage','occupied space','used disk space','storage in use'],['total storage capacity','full disk size','total space','storage capacity']]
def row(q,j,kind):
 a=kind=='read'
 return dict(q=q,field=fields[j] if a else None,tool='battery' if j<5 else 'storage',act='ask' if kind in ['read','multi'] else kind,steps='multi' if kind=='multi' else 'single',decision='read' if a else 'defer',time='now',target='phone')
def typo(n,r):
 i=r.choice([i for i in range(1,len(n)-1) if n[i-1:i+2].isalpha() and n[i]!=n[i+1]])
 return r.choice([n[:i]+n[i+1:],n[:i]+n[i+1]+n[i]+n[i+2:],n[:i]+n[i]+n[i:]])
r=random.Random(843)
base=read('balanced/train');assert len(base)==8870
meta=read('selective/initial')
def key(q):return ''.join(c for c in q.lower() if c.isalnum())
seen={key(x['q']) for x in base+read('selective/cal')+read('selective/val')}
groups=[]
negs=[('multi','Read X and Y.'),('multi','Get both X and Y for me'),('deny','Do not check X or Y.'),('explain','Explain the difference between X and Y.'),('multi','Tell me X as well as Y.'),('state','I have checked X and Y already.'),('deny','Please leave both X and Y alone.'),('explain','How can I see X and Y?')]
for h,line in enumerate((p/'trainframes.txt').read_text().splitlines()):
 want,t=line.split('|')
 for j,k in [*itertools.combinations(range(5),2),*itertools.combinations(range(5,8),2)]:
  for mode in range(3):
   x,y=r.choice(names[j]),r.choice(names[k])
   if mode==1:x=typo(x,r)
   if mode==2:y=typo(y,r)
   kind,b=r.choice(negs)
   z=[row(t.replace('X',u).replace('Y',v),a if want=='X' else l,'read') for u,v,a,l in [(x,y,j,k),(y,x,k,j)]]
   if any(key(d['q']) in seen for d in z):continue
   assert z[0]['field']!=z[1]['field']
   for d,(u,v) in zip(z,[(x,y),(y,x)]):
    prefix=t.split(want)[0].replace('X',u).replace('Y',v)
    phrase=u if want=='X' else v
    assert d['q'][len(prefix):].startswith(phrase)
    d['mark']=[len(prefix),len(prefix)+len(phrase)]
   seen.update(key(d['q']) for d in z)
   groups.append(z+[row(b.replace('X',u).replace('Y',v),j,kind) for u,v in [(x,y),(y,x)]])
train=base+sum(groups,[]);print('groups',len(groups),'rows',len(train))
put('train',train);put('labels',[[ls.index(x[k]) if x.get(k) in ls else -100 for k,ls in zip(meta['tasks'],meta['labels'])] for x in train])
for n in ['cal','val']:put(n,read('selective/'+n))
