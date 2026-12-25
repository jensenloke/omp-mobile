from pathlib import Path
import sys,json,random,collections
sys.path.insert(0,'natural')
from screen import old,key,v
p=Path('transfer')
old+=json.load(open('natural/inputs.json'))+json.load(open('variations/inputs.json'))+json.load(open('variations/single.json'))+[x['q'] for x in json.load(open('transfer/train.json'))]
mx=v.fit_transform(old);seen=set(map(key,old))
names=dict(percentage=['percent left on the battery','battery percentage','remaining battery charge in percent'],status=['battery charging status','charging state','charging or discharging status'],plugged=['charger connection state','plugged-in status','external power source'],health=['battery health indicator','battery health reading','reported battery condition'],temperature=['battery temperature in degrees','battery temperature','current battery temp'],free=['remaining free space','unused internal storage','free storage in gigs'],used=['amount of space used','occupied storage in GB','used space on internal storage'],total=['total size of internal storage','overall storage capacity','full disk capacity'])
rng=random.Random(4917);data=[];excluded=[]
def row(q,f,g,i,k):
 return dict(q=q,field=f,group=g,pair=i,kind=k,label='pass' if not f else 'storage' if f in ['free','used','total'] else 'battery')
def admit(rows):
 sim=(v.transform([x['q'] for x in rows])@mx.T).max(axis=1).toarray().ravel()
 ks=[key(x['q']) for x in rows]
 if len(set(ks))!=len(rows) or seen.intersection(ks) or max(sim)>=.85:excluded.extend(rows);return
 for x,s in zip(rows,sim):x['near']=float(s)
 data.extend(rows);seen.update(ks)
for g,line in enumerate((p/'frames.txt').read_text().splitlines()):
 kind,pos,neg=line.split('|')
 for j,(field,opts) in enumerate(names.items()):
  i=8*g+j;noun=rng.choice(opts);words=noun.split();t=rng.choice([a for a,w in enumerate(words) if len(w)>=4])
  w=words[t];b=rng.choice([a for a in range(1,len(w)-1) if w[a].isalpha() and w[a+1].isalpha() and w[a]!=w[a+1]] or [1])
  words[t]=[w[:b]+w[b+1:],w[:b]+w[b+1]+w[b]+w[b+2:],w[:b]+w[b]+w[b:]][(g+j)%3]
  admit([row(pos.replace('#',noun),field,g,i,'clean'),row(pos.replace('#',' '.join(words)),field,g,i,'edited'),row(neg.replace('#',noun),None,g,i,kind)])
for j,l in enumerate((p/'free.txt').read_text().splitlines()):
 f,q=l.split('|');admit([row(q,None if f=='pass' else f,-1,1000+j,'free')])
rng.shuffle(data)
print(len(data),collections.Counter(d['kind'] for d in data),collections.Counter(d['label'] for d in data if d['group']==-1),len(excluded))
for k,a in [('test',data),('inputs',[x['q'] for x in data]),('excluded',excluded)]:(p/(k+'.json')).write_text(json.dumps(a))
