import json,collections,csv
from pathlib import Path
p=Path('rank')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test')
G=collections.defaultdict(dict)
for i,d in enumerate(D):
 if d['set']<500:G[d['set']][d['slot']]=i
out={}
for k in ['ranker','nonece','ranker2','nonece2','swaploss','tagged','tagged2','controlspan','controlspan2','loss2']:
 if not (p/(k+'.json')).exists():continue
 r=read(k);z=r['rows'];labels=json.load(open('selective/initial.json'))['labels'][2]
 field=[labels[max(range(9),key=lambda j:v[10+j])] for v in z]
 out[k]={}
 def ok(i):return z[i][:2]==[D[i]['label'],D[i]['field']]
 for t in ['all','ordinal','context','correction','exclusion']:
  a=collections.Counter()
  for g,x in G.items():
   if t!='all' and D[x[0]]['type']!=t:continue
   for j in range(2):
    u,v,n=x[j],x[j+2],x[j+4]
    assert D[u]['field']!=D[v]['field'] and D[n]['label']=='pass'
    a['n']+=1
    a['trios']+=int(ok(u) and ok(v) and z[n][0]=='pass')
    a['rawTrios']+=int(field[u]==D[u]['field'] and field[v]==D[v]['field'] and field[n]=='none')
    a['rawNeither']+=int(field[n]=='none')
    a['unwanted']+=int(z[n][0]!='pass')
    for i,h in [(u,v),(v,u)]:
     a['hit']+=int(ok(i))
     a['wrong']+=int(z[i][0]!='pass' and not ok(i))
     a['rawNoneOnRequest']+=int(field[i]=='none')
     a['rawRival']+=int(field[i]==D[h]['field'])
     a['rawHit']+=int(field[i]==D[i]['field'])
  out[k][t]=dict(a)
 print(k,out[k]['all'],'ordinal',out[k]['ordinal']['trios'])
(p/'detailed.json').write_text(json.dumps(out,indent=2))
