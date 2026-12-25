from metrics import *
from sklearn.feature_extraction.text import TfidfVectorizer
import hashlib
def key(q):return ''.join(c for c in q.lower() if c.isalnum())
old=[x['q'] for x in read('train')+read('audit')]
for b in ('classifier','capability','multitask','abstain'):
 for f in ['train','cal']:old.extend(x['q'] for x in json.load(open(b+'/'+f+'.json')))
v=TfidfVectorizer(analyzer='char',ngram_range=(3,3),lowercase=True,dtype=np.float32)
mx=v.fit_transform(old)
noun={
'percentage':['battery percentage','remaining charge','battery level','charge left in the battery','battery charge percentage','remaining battery percent'],
'temperature':['battery temperature','battery temperature in Celsius','battery temp','battery sensor temperature'],
'health':['battery health','battery health status','reported battery condition','Android battery health rating'],
'status':['charging status','battery charging state','charging state','battery charge status'],
'plugged':['external power source','charger connection status','power source','plugged-in status'],
'free':['unused storage space','available disk space','remaining storage space','free space on internal storage'],
'used':['used storage space','disk usage','amount of storage in use','occupied disk space'],
'total':['total storage capacity','internal disk size','total space on internal storage','storage capacity']}
out=[];seen=set(map(key,old));reject=[];rng=np.random.default_rng(801)
for group,line in enumerate((p/'frames.txt').read_text().splitlines()):
 kind,s,t=line.split('|')
 for f,opts in noun.items():
  n=rng.choice(opts);a,b=[q.replace('#',n) for q in (s,t)]
  sim=(v.transform([a,b])@mx.T).max(axis=1).toarray().ravel()
  if max(sim)>=.85 or key(a) in seen or key(b) in seen:reject.append([a,b,float(max(sim))]);continue
  seen.update([key(a),key(b)])
  for i,q in enumerate([a,b]):
   out.append(dict(q=q,label='pass' if i else 'storage' if f in ['free','used','total'] else 'battery',field=None if i else f,group=group,kind=kind,near=float(sim[i])))
print('pairs',len(out)//2,'excluded',len(reject),max(x['near'] for x in out))
assert len(out)>=800
(p/'blind.json').write_text(json.dumps(out));(p/'excluded.json').write_text(json.dumps(reject))
perm=np.random.default_rng(52).permutation(len(out)).tolist()
(p/'order.json').write_text(json.dumps(perm));(p/'testInputs.json').write_text(json.dumps([out[i]['q'] for i in perm]))
