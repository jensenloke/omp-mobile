import random,sys,json,collections
from pathlib import Path
sys.path.insert(0,'natural')
from screen import old,key,v
p=Path('active')
for f in ['natural/inputs','variations/inputs','variations/single','transfer/inputs','transfer/stressInputs','balanced/inputs','reversal/inputs','span/inputs','rank/inputs','candidate/inputs','cascade/inputs','cancel/inputs','revision/inputs','revision/initial/inputs','rethink/inputs','reviewer/inputs','whole/inputs','suffice/inputs']:old+=json.load(open(f+'.json'))
for f in ['transfer/train','transfer/excluded','balanced/train','balanced/excluded','reversal/train','span/train','selective/cal','selective/val','reversal/excluded','candidate/train','cancel/train','revision/train','rank/train','rethink/train','whole/train','suffice/train','active/a/train','active/b/train']:old+=[x['q'] for x in json.load(open(f+'.json'))]
seen=set(map(key,old));mx=v.fit_transform(old);rng=random.Random(140835)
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
def lines(n):
 text=(p/(n+'.txt')).read_text()
 for i,c in enumerate(text):
  if c in 'XY':assert not (i and text[i-1].isalpha()) and not text[i+1:i+2].isalpha()
 return text.splitlines()
for g,line in enumerate(lines('triples')):
 style,start,a,b,c=line.split('|');a,b,c=[start+' '+v for v in (a,b,c)]
 for l,(j,k) in enumerate(combos):
  x,y=rng.choice(names[j]),rng.choice(names[k])
  trial=[]
  for swap,(u,w,first,second) in enumerate([(x,y,j,k),(y,x,k,j)]):
   for h,(pattern,answer,kind) in enumerate([(a,first,'keep'),(b,second,'switch'),(c,None,'cancel')]):
    assert pattern.index('X')<pattern.index('Y')
    q=pattern.replace('X',u).replace('Y',w)
    d=row(q,fields[answer] if answer is not None else None,g,16*g+2*l+swap,h,kind,style)
    d.update(first=fields[first],second=fields[second])
    trial.append(d)
  admit(trial)
for g,line in enumerate(lines('revivals')):
 start,a,b=line.split('|');a,b=start+' '+a,start+' '+b
 for j,f in enumerate(fields):
  x=rng.choice(names[j])
  admit([row(t.replace('X',x),f if h==0 else None,100+g,350+8*g+j,h,kind,'single') for h,(t,kind) in enumerate([(a,'restore'),(b,'withdraw')])])
for g,t in enumerate(lines('ordinary')):
 for j,f in enumerate(fields):
  x=rng.choice(names[j])
  h=rng.choice([i for i in range(1,len(x)-1) if x[i-1:i+2].isalpha() and x[i]!=x[i+1]])
  e=[x[:h]+x[h+1:],x[:h]+x[h+1]+x[h]+x[h+2:],x[:h]+x[h]+x[h:]][(j+g)%3]
  admit([row(t.replace('X',v),f,200+g,500+8*g+j,i,k,'ordinary') for i,(v,k) in enumerate([(x,'clean'),(e,'typo')])])
for g,t in enumerate(lines('guards')):
 for j in range(8):
  x=rng.choice(names[j]);y=rng.choice(names[[3,2,1,0,3,6,7,5][j]])
  admit([row(t.replace('X',x).replace('Y',y),None,300+g,800+8*g+j,0,'guard','guard')])
for g,line in enumerate(lines('matched')):
 for l,(j,k) in enumerate(combos+[(0,5),(1,6),(3,7),(4,5)]):
  x,y=rng.choice(names[j]),rng.choice(names[k])
  trial=[]
  for swap,(u,w,a,b) in enumerate([(x,y,j,k),(y,x,k,j)]):
   for h,(t,kind) in enumerate(zip(line.split('|'),['both','reject','mention'],strict=True)):
    assert t.index('X')<t.index('Y')
    d=row(t.replace('X',u).replace('Y',w),fields[a] if h else None,400+g,900+24*g+2*l+swap,h,kind,'same' if l<8 else 'cross')
    d.update(probe=fields[a],second=fields[b]);trial.append(d)
  admit(trial)
for g,line in enumerate(lines('tasks')):
 for j,f in enumerate(fields):
  x=rng.choice(names[j]);trial=[]
  for h,(t,kind) in enumerate(zip(line.split('|'),['extra','only'],strict=True)):
   d=row(t.replace('X',x),f if h else None,500+g,1350+8*g+j,h,kind,'task')
   d.update(probe=f);trial.append(d)
  admit(trial)
rng.shuffle(D)
print(len(D),collections.Counter(x['kind'] for x in D),len(ex),max(x['near'] for x in D))
for f,a in [('test',D),('inputs',[x['q'] for x in D]),('excluded',ex),('probes',[d.get('probe') for d in D])]: (p/(f+'.json')).write_text(json.dumps(a))
assert len(D)==2112 and not ex
