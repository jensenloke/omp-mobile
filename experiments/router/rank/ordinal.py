import json,collections
from pathlib import Path
p=Path('rank')
def read(k):return json.load(open(p/(k+'.json')))
D=read('test');G=collections.defaultdict(dict)
for i,d in enumerate(D):
 if d['set']<500:G[d['set']][d['slot']]=i
labels=json.load(open('selective/initial.json'))['labels'][2]
for k in ['ranker','ranker2','nonece','nonece2','tagged','tagged2','swaploss','loss2','controlspan']:
 if not (p/(k+'.json')).exists():continue
 z=read(k)['rows'];f=[labels[max(range(9),key=lambda j:r[10+j])] for r in z]
 c=collections.Counter()
 for group in G.values():
  for j in range(2):
   i,h,n=[group[j+t] for t in [0,2,4]]
   if D[i]['type']!='ordinal':continue
   c['rawBoth']+=int(f[i]==D[i]['field'] and f[h]==D[h]['field'])
   c['same']+=int(f[i]==f[h])
   c['gatedBoth']+=int(all(z[t][:2]==[D[t]['label'],D[t]['field']] for t in [i,h]))
 print(k,c)
 if k=='ranker':
  for j in [0,2,4]:
   i=G[0][j];print(D[i]['q'],f[i],z[i][:2])
