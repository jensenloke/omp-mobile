import json,random,itertools
from pathlib import Path
p=Path('candidate')
def read(n):return json.load(open(n+'.json'))
def put(n,x):(p/(n+'.json')).write_text(json.dumps(x))
fields=['percentage','status','plugged','health','temperature','free','used','total']
names=[['battery percentage','battery charge level','percent remaining','remaining battery percent'],['charging status','charging state','battery charging status','charge status'],['plugged-in status','charger connection status','external power source','plug connection'],['battery health','battery condition','battery health rating','battery health status'],['battery temperature','temperature of my battery','battery temp','battery temperature in degrees'],['available storage','free space','unused disk space','free internal storage'],['used storage','occupied space','used disk space','storage in use'],['total storage capacity','full disk size','total space','storage capacity']]
def typo(n,r):
 i=r.choice([i for i in range(1,len(n)-1) if n[i-1:i+2].isalpha() and n[i]!=n[i+1]])
 return r.choice([n[:i]+n[i+1:],n[:i]+n[i+1]+n[i]+n[i+2:],n[:i]+n[i]+n[i:]])

r=random.Random(1749)
put('fields',fields)
put('descriptions',['battery percentage','charging status','charger connection type','battery health','battery temperature','free disk space','used disk space','total storage capacity'])
frames=[]
for i,line in enumerate(Path('rank/trainframes.txt').read_text().splitlines(),1):
 w,q=line.split('|')
 other='M' if i in [11,12,13,14,19,22,26,35,51,52,59,60,61,62] or 37<=i<=46 or i in [49,50] else 'X'
 frames.append(('R'+other if w=='X' else other+'R',q))
frames.extend(tuple(s.split('|')) for s in (p/'extra.txt').read_text().splitlines())
rows={}
def add(q,roles):
 codes=''.join(roles.get(i,'A') for i in range(8))
 if q in rows:assert rows[q]==codes
 rows[q]=codes
for role,q in frames:
 for j,k in [*itertools.combinations(range(5),2),*itertools.combinations(range(5,8),2)]:
  for mode in [0,1]:
   x,y=r.choice(names[j]),r.choice(names[k])
   if mode==1:
    if r.random()<.5:x=typo(x,r)
    else:y=typo(y,r)
   for a,b,u,v in [(j,k,x,y),(k,j,y,x)]:
    add(q.replace('X',u).replace('Y',v),{a:role[0],b:role[1]})
for j in range(8):
 for x in names[j]:
  for role,templates in [('R',['Check X','Please tell me X now','Can I see X on this phone?','Read X for me','How about my X?','What is X right now?','Show me X','Look up X please']),('X',['Cancel the check of X','Please do not show X','Get X. Actually never mind.','I no longer want X','Never read X']),('M',['I saw X before','How do I find X?','Explain what X means','My notes mention X','I already have X','Why does X change?'])]:
   for t in templates:
    for v in [x,typo(x,r)]:add(t.replace('X',v),{j:role})
out=[dict(q=q,roles=v) for q,v in rows.items()]
put('train',out);print('train',len(out))
