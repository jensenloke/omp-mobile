from pathlib import Path
import json,csv,collections
p=Path('rank')
def read(k):return json.load(open(p/(k+'.json')))
D=read('test');C=read('choices');R=read('forced')
with (p/'fields.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['method','reading','n','raw_correct','raw_none','correct','wrong','defer'])
 for k in R:
  for v in sorted({d['field'] for d in D if d['kind']=='flip'}):
   ix=[i for i,d in enumerate(D) if d['kind']=='flip' and d['field']==v]
   correct=sum(C[k][i]==D[i]['label']+'.'+v for i in ix)
   passed=sum(C[k][i]=='pass' for i in ix)
   w.writerow([k,v,len(ix),sum(R[k][i]==v for i in ix),sum(R[k][i]=='none' for i in ix),correct,len(ix)-passed-correct,passed])
with (p/'cancellations.csv').open('w') as f:
 w=csv.writer(f);keys=['ranker','ranker2','nonece','nonece2','tagged','swaploss']
 w.writerow(['frame','question']+keys)
 for i,d in enumerate(D):
  if d['kind']=='neither' and d['type']=='correction':w.writerow([d['frame'],d['q']]+[C[k][i] for k in keys])
