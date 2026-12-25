import random,sys,json,collections
from pathlib import Path
sys.path.insert(0,'natural')
from screen import old,key,v
p=Path('candidate')
for f in ['natural/inputs','variations/inputs','variations/single','transfer/inputs','transfer/stressInputs','balanced/inputs','reversal/inputs','span/inputs','rank/inputs']:old+=json.load(open(f+'.json'))
for f in ['transfer/train','transfer/excluded','balanced/train','balanced/excluded','reversal/train','span/train','selective/cal','selective/val','reversal/excluded','candidate/train']:old+=[x['q'] for x in json.load(open(f+'.json'))]
seen=set(map(key,old));mx=v.fit_transform(old);rng=random.Random(793857)
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery level in percent','remaining charge percentage'],['charging status','battery charging state','charging versus discharging status'],['external power source','plugged-in status','charger connection type'],['battery health status','battery condition rating','Android battery health'],['battery temperature','battery temperature in degrees','battery temp in Celsius'],['free disk space','available storage in GB','unused internal storage'],['occupied disk space','used storage in GB','storage already used'],['total disk size','overall storage capacity','full internal storage capacity']]
D=[];ex=[]
def row(q,f,g,i,j,k,t):
 return dict(q=q,field=f,frame=g,set=i,slot=j,kind=k,type=t,label='pass' if not f else 'storage' if f in fields[5:] else 'battery')
def admit(a):
 ks=[key(x['q']) for x in a];s=(v.transform([x['q'] for x in a])@mx.T).max(axis=1).toarray().ravel()
 if seen.intersection(ks) or len(set(ks))!=len(a) or max(s)>=.85:ex.extend(a);return
 for x,m in zip(a,s):x['near']=float(m)
 seen.update(ks);D.extend(a)
combos=[(0,1),(0,3),(1,2),(3,4),(0,4),(5,6),(5,7),(6,7)]
for g,line in enumerate((p/'frames.txt').read_text().splitlines()):
 t,ra,rb,rc,a,b,c=line.split('|')
 for l,(j,k) in enumerate(combos):
  x=rng.choice(names[j]);y=rng.choice(names[k])
  qs=[s.replace('X',u).replace('Y',v) for s in [a,b] for u,v in [(x,y),(y,x)]]
  assert all(s.count('X')==s.count('Y')==1 and s.index('X')<s.index('Y') for s in [a,b,c])
  group=[row(q,fields[o],g,8*g+l,h,'flip',t) for h,(q,o) in enumerate(zip(qs,[j,k,k,j]))]
  for h,d in enumerate(group):
   u,vv=(x,y) if h%2==0 else (y,x)
   q=d['q'];i1=q.index(u);i2=q.index(vv,i1+len(u))
   marks=[[i1,i1+len(u)],[i2,i2+len(vv)]]
   d['mark'],d['rival']=marks[::1 if h<2 else -1]
  for h,(u,vv) in enumerate([(x,y),(y,x)]):
   group.append(row(c.replace('X',u).replace('Y',vv),None,g,8*g+l,4+h,'neither',t))
  for d,role in zip(group,[ra,ra,rb,rb,rc,rc]):
   order=[j,k] if d['slot']%2==0 else [k,j]
   labels=['A']*8
   for idx,code in zip(order,role):labels[idx]=code
   d['roles']=''.join(labels)
   assert [fields[a] for a,vv in enumerate(labels) if vv=='R']==([d['field']] if d['field'] else [])
  admit(group)
for g,line in enumerate((p/'guards.txt').read_text().splitlines()):
 t,a,b=line.split('|')
 for j,f in enumerate(fields):
  x=rng.choice(names[j]);y=rng.choice(names[[3,2,1,0,3,6,7,5][j]])
  h=rng.choice([i for i in range(1,len(x)-1) if x[i-1:i+2].isalpha() and x[i]!=x[i+1]])
  e=[x[:h]+x[h+1:],x[:h]+x[h+1]+x[h]+x[h+2:],x[:h]+x[h]+x[h:]][(j+g)%3]
  admit([row(s.replace('X',n).replace('Y',y),f if l<2 else None,100+g,500+8*g+j,l,k,t) for l,(k,s,n) in enumerate([('clean',a,x),('typo',a,e),('defer',b,x),('deferTypo',b,e)])])
for i,line in enumerate((p/'free.txt').read_text().splitlines()):
 f,q=line.split('|');admit([row(q,None if f=='pass' else f,200+i,1000+i,0,'free','free')])
rng.shuffle(D)
print(len(D),collections.Counter(x['kind'] for x in D),len(ex),max(x['near'] for x in D))
for f,a in [('test',D),('inputs',[x['q'] for x in D]),('excluded',ex)]: (p/(f+'.json')).write_text(json.dumps(a))
