from pathlib import Path
import json,collections
from scipy.special import softmax
import numpy as np
p=Path('candidate')
def read(k):return json.load(open(p/(k+'.json')))
D=read('test');fields=read('fields')
out={}
for k in ['cross','cross2','jointrole','jointrole2','ranker','ranker2','tagged','swaploss']:
 if not (p/(k+'.json')).exists():continue
 r=read(k);rows=r['rows']
 a=collections.defaultdict(collections.Counter);group=collections.defaultdict(dict)
 def good(i):return rows[i][:2]==[D[i]['label'],D[i]['field']]
 if r.get('roles'):
  prob=softmax(np.array(r['roles']).reshape(-1,8,4),axis=2);req=prob[:,:,0]
  allow=(req.max(1)>=.8)&((req>=.2).sum(1)==1)
  first=req.argmax(1)
 for i,d in enumerate(D):
  if d['set']>=500:continue
  group[d['set']][d['slot']]=i
  for t in [d['type'],'all']:
   b=a[t]
   b['n']+=1
   pos=d['kind']=='flip'
   b['correct']+=int(good(i))
   b['wrong']+=int(rows[i][0]!='pass' and pos and not good(i))
   b['unwanted']+=int(rows[i][0]!='pass' and not pos)
   if r.get('roles'):
    ok=fields[first[i]]==d['field']
    b['roleOnlyCorrect']+=int(allow[i] and ok)
    b['roleOnlyWrong']+=int(allow[i] and pos and not ok)
    b['roleOnlyUnwanted']+=int(allow[i] and not pos)
    b['bothLabels']+=int(all('RXMA'[int(prob[i,j].argmax())]==c for j,c in enumerate(d['roles']) if c!='A'))
 for z in group.values():
  for j in range(2):
   i,h,n=z[j],z[j+2],z[j+4]
   for t in [D[i]['type'],'all']:
    b=a[t];b['complete']+=int(good(i) and good(h) and rows[n][0]=='pass')
    if r.get('roles'):
     b['roleOnlyComplete']+=int(all(allow[v] and fields[first[v]]==D[v]['field'] for v in [i,h]) and not allow[n])
     b['bothSwitched']+=int(all('RXMA'[int(prob[v,jj].argmax())]==c for v in [i,h] for jj,c in enumerate(D[v]['roles']) if c!='A'))
 out[k]=dict(a);print(k,dict(a['all']),a['ordinal']['complete'])
(p/'diagnostics.json').write_text(json.dumps(out,indent=2))
