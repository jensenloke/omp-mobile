from pathlib import Path
import csv,json,sys,numpy as np
sys.path.insert(0,'selective')
from metrics import scores
p=Path('transfer')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');T=read('stress');L=read('locked')
assert [x['q'] for x in T]==read('stressInputs')
models=['expanded','div4','cost4','repeat','simple','replicate']
raw={};tot={}
for k in models:
 a=read(k)['rows'];b=read('stress-'+k)['rows'];cfg=L[k]
 s=scores([x[2:] for x in b],T,cfg)
 pred=np.where(s['gate']&(s['score']>=cfg['cut']),s['tool'],'pass')
 assert len(b)==320 and all(x[0]==t and (t=='pass' or x[1]==f) for x,t,f in zip(b,pred,s['field']))
 c={x['pair']:r[0]!='pass' for x,r in zip(D,a) if x['group']>=0 and not x['field']}
 before=np.array([c[x['pair']] for x in T]);after=pred!='pass'
 raw[k]=list(zip(before,after))
 tot[k]=dict(before=int(before.sum()),after=int(after.sum()),new=int((~before&after).sum()),removed=int((before&~after).sum()),by={t:int(after[[d['kind']==t for d in T]].sum()) for t in sorted(set(x['kind'] for x in T))})
 print(k,tot[k])
(p/'sensitivity.json').write_text(json.dumps(tot,indent=2))
with (p/'stress.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['original','edited','kind',*[k+' '+s for k in models for s in ['original','edited']]])
 for i,x in enumerate(T):
  q=next(d['q'] for d in D if d['pair']==x['pair'] and not d['field'])
  w.writerow([q,x['q'],x['kind'],*['proposed' if v else 'deferred' for k in models for v in raw[k][i]]])
