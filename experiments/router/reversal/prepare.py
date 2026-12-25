import json,random,itertools
from pathlib import Path
p=Path('reversal')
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
   seen.update(key(d['q']) for d in z)
   groups.append(z+[row(b.replace('X',u).replace('Y',v),j,kind) for u,v in [(x,y),(y,x)]])
train=base+sum(groups,[]);print('groups',len(groups),'rows',len(train))
put('train',train);put('labels',[[ls.index(x[k]) if x.get(k) in ls else -100 for k,ls in zip(meta['tasks'],meta['labels'])] for x in train])
for n in ['cal','val']:put(n,read('selective/'+n))
for f in ['tokenize.mjs','export.py']:(p/f).write_text((Path('balanced')/f).read_text().replace('balanced/','reversal/').replace("Path('balanced')","Path('reversal')"))
s=Path('balanced/train.py').read_text().replace('range(4):','range(6):').replace('epochs=4','epochs=6').replace('/650)','/975)')
s=s.replace("size=320 if method=='pairs' else (len(Y)-5062)//4","size=952").replace('  for step,ii',"""  ng=(len(Y)-8870)//4
  order=t.cat([t.randperm(ng,device='cuda') for _ in range(2)])[:149*5]
  rev=(8870+order[:,None]*4+t.arange(4,device='cuda')).flatten()
  for step,ii""").replace('ix=t.cat([tri,ii,supp])','ix=t.cat([tri,ii,supp,rev[step*20:(step+1)*20]])')
s=s.replace("if method=='focus':","if True:").replace('logits[2][-20:]','logits[2][-40:-20]').replace('yy[-20:,2]','yy[-40:-20,2]')
s=s.replace('   loss.backward()',"""   z=logits[2][-20:].reshape(5,4,-1)[:,:2]
   y=yy[-20:,2].reshape(5,4)[:,:2]
   loss+=.8*F.cross_entropy(z.flatten(0,1),y.flatten())
   if method=='penalty':
    # Smooth penalty for putting probability mass on the same field on both sides.
    prob=F.softmax(z/2,dim=-1)
    collision=(prob[:,0]*prob[:,1]).sum(-1)
    # Both orientations must prefer their requested field over its rival.
    margins=(z.gather(2,y.unsqueeze(-1))-z.gather(2,y.flip(1).unsqueeze(-1))).squeeze(-1)
    loss+=.7*collision.mean()+.35*F.softplus(1.5-margins.min(dim=1).values).mean()
   loss.backward()""")
s=s[:s.index('for name,method,seed in')]+"""for name,method,seed in [('swaploss','penalty',125),('swapce','control',125),('loss2','penalty',218),('ce2','control',218)]:
 if not os.path.exists(name+'/run.json'):run(name,1,4,method,seed)
 gc.collect();t.cuda.empty_cache()
"""
(p/'train.py').write_text(s)
