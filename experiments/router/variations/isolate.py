from pathlib import Path
import json
p=Path('variations')
D=json.loads((p/'labels.json').read_text())
Q=[]
for x in D:
 if x['kind']!='direct':continue
 q=x['q'];t=next(d['q'] for d in D if d['group']==x['group'] and d['kind']=='typo')
 text=next(q[:i]+q[i+1:] for i in range(len(q)) if (q[:i]+q[i+1:]).lower().rstrip('?.')==t)
 assert len(q)==len(text)+1
 Q.append(text)
assert len(Q)==len(set(Q))==126
(p/'single.json').write_text(json.dumps(Q))
