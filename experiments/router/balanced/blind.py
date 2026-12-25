from pathlib import Path
import random,json,sys,collections
sys.path.insert(0,'natural')
from screen import old,key,v
p=Path('balanced')
for f in ['natural/inputs','variations/inputs','variations/single','transfer/inputs','transfer/stressInputs']:old+=json.load(open(f+'.json'))
for f in ['transfer/train','balanced/train','transfer/excluded']:old+=[x['q'] for x in json.load(open(f+'.json'))]
mx=v.fit_transform(old);seen=set(map(key,old))
r=random.Random(931);D=[];ex=[]
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery charge percentage','battery percent remaining','battery level as a percentage'],['charging status','battery charging state','charging versus discharging status'],['external power connection type','plugged-in status','charger connection status'],['current battery health','battery health rating','battery condition reported by Android'],['battery temperature reading','battery temp in Celsius','temperature of the phone battery'],['available space on internal storage','free disk space','unused storage in GB'],['used storage in GB','amount of occupied disk space','internal storage already used'],['total disk size','overall internal storage capacity','total storage in gigabytes']]
def row(q,f,k,g,i,t):return dict(q=q,field=f,kind=k,group=g,pair=i,type=t,label='pass' if not f else 'storage' if f in fields[5:] else 'battery')
def admit(rows):
 ks=[key(x['q']) for x in rows];s=(v.transform([x['q'] for x in rows])@mx.T).max(axis=1).toarray().ravel()
 if seen.intersection(ks) or len(set(ks))!=len(ks) or max(s)>=.85:ex.extend(rows);return
 for x,m in zip(rows,s):x['near']=float(m)
 seen.update(ks);D.extend(rows)
for g,line in enumerate((p/'frames.txt').read_text().splitlines()):
 t,a,b=line.split('|')
 for j,f in enumerate(fields):
  i=g*8+j;n=r.choice(names[j]);words=n.split();h=r.choice([k for k,u in enumerate(words) if len(u)>=4]);w=words[h]
  u=r.choice([k for k in range(1,len(w)-1) if w[k:k+2].isalpha() and w[k]!=w[k+1]])
  words[h]=[w[:u]+w[u+1:],w[:u]+w[u+1]+w[u]+w[u+2:],w[:u]+w[u]+w[u:]][i%3]
  m=' '.join(words)
  admit([row(s.replace('#',x),l,k,g,i,t) for s,x,l,k in [(a,n,f,'read'),(a,m,f,'typo'),(b,n,None,'pass'),(b,m,None,'stoptypo')]])
for g,s in enumerate((p/'swap.txt').read_text().splitlines()):
 for i,(j,k) in enumerate([(0,3),(0,1),(1,2),(3,4),(5,6),(5,7),(6,7),(0,4)]):
  a,b=r.choice(names[j]),r.choice(names[k]);wantX=g not in [1,2,6]
  admit([row(s.replace('X',x).replace('Y',y),fields[h if wantX else l],'contrast',-1,500+8*g+i,fields[j]+' vs '+fields[k]) for x,y,h,l in [(a,b,j,k),(b,a,k,j)]])
for j,line in enumerate((p/'free.txt').read_text().splitlines()):
 f,q=line.split('|');admit([row(q,None if f=='pass' else f,'free',-2,1000+j,'free')])
r.shuffle(D)
print(len(D),collections.Counter(x['kind'] for x in D),collections.Counter(x['label'] for x in D if x['kind']=='free'),len(ex))
for f,a in [('test',D),('inputs',[x['q'] for x in D]),('excluded',ex)]: (p/(f+'.json')).write_text(json.dumps(a))
