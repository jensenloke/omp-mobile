import json,numpy as np
from pathlib import Path
import sys
p=Path('active/local' if '--local' in sys.argv else 'active')
def read(n):return json.loads((p/(n+'.json')).read_text())
D,R,L=json.load(open('active/test.json')),read('scores'),read('legacy')
assert len(D)==len(R)==len(L)==2112
out={}
for k in ('regex','tfidf','previous','agree','older','checkAll','priorAll','stage','updated','updated2'):
 v=[l[k] if k in l else r['d'][k].split('.')[0] for l,r in zip(L,R)]
 assert set(v)<=set(['pass','battery','storage','other'])
 a=out[k]={}
 for group,parts in [('ordinary',['clean','typo']),('cancelled',['cancel','withdraw']),('guard',['guard']),('both',['both']),('extra',['extra']),('remaining',['keep','switch','restore','mention','reject','only'])]:
  cases=[(x,d['label']) for x,d in zip(v,D) if d['kind'] in parts]
  a[group]=dict(n=len(cases),rightTool=sum(x==y!='pass' for x,y in cases),proposed=sum(x!='pass' for x,y in cases))
 if k in ('regex','tfidf'):a['medianMs']=float(np.median([l['ms'][int(k=='tfidf')] for l in L]))
 print(k,a['ordinary'],a['cancelled'])
(p/'tools.json').write_text(json.dumps(out,indent=2))
