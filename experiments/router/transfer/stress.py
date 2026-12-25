import json,random
from pathlib import Path
p=Path('transfer');D=json.load(open(p/'test.json'));frames=(p/'frames.txt').read_text().splitlines();out=[]
for x in D:
 if x['group']<0 or x['label']!='pass':continue
 g=x['group'];kind,s,t=frames[g].split('|')
 a,b=s.split('#')
 def noun(k):
  q=next(y['q'] for y in D if y['pair']==x['pair'] and y['kind']==k)
  return q[len(a):len(q)-len(b)]
 assert x['q']==t.replace('#',noun('clean'))
 out.append(dict(x,q=t.replace('#',noun('edited'))))
assert len(set(x['q'] for x in out))==len(out)==320
(p/'stress.json').write_text(json.dumps(out))
(p/'stressInputs.json').write_text(json.dumps([x['q'] for x in out]))
s=(p/'core.mjs').read_text().replace('transfer/inputs.json','transfer/stressInputs.json').replace("stem='transfer/'","stem='transfer/stress-'")
(p/'stress.mjs').write_text(s)
