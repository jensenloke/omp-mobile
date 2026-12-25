from pathlib import Path
import json,collections
p=Path('reversal')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test')
rows={k:read(k)['rows'] for k in ['swaploss','swapce','focus','loss2','ce2']}
O={}
for a,b in [('swaploss','swapce'),('swaploss','focus'),('loss2','ce2')]:
 counts=collections.Counter()
 for d,r,s in zip(D,rows[a],rows[b]):
  if d['kind']!='flip':continue
  def label(t):return 'defer' if t[0]=='pass' else 'hit' if t[0]==d['label'] and t[1]==d['field'] else 'wrong'
  counts[label(r)+' / '+label(s)]+=1
 O[a+' vs '+b]=dict(counts);print(a,b,counts)
(p/'overlap.json').write_text(json.dumps(O,indent=2))
