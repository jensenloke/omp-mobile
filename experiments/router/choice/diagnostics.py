"""Summarize prior-question probes, separate from held-out evaluation."""
from pathlib import Path
import json
p=Path('choice')
gold={1:'battery',10:'storage',2:'battery',4:'skip',12:'battery',22:'storage'}
out={}
for f in ['dev','native','shown','words','examples']:
 for line in (p/(f+'-results.jsonl')).read_text().splitlines():
  d=json.loads(line);k=d.get('type',f);r=d['result']
  x=out.setdefault(k,dict(n=0,correct=0,error=0,incorrect=0))
  x['n']+=1
  target=gold[d['i']]
  if k in ['one','two']:y=r if r in ('battery','storage') else None
  elif k in ['shown','native']:
   calls=r[1] if isinstance(r,list) and r[0]=='tool_calls' else []
   y=calls[0]['name'].removeprefix('read_') if len(calls)==1 and json.loads(calls[0]['arguments'])=={} else None
  else:
   y=r[1].strip() if r[0]=='stop' else None
   if k=='label':y={'B':'battery','S':'storage','N':'skip'}.get(y)
   if y not in gold.values():y=None
  x['correct' if y==target else 'incorrect' if y else 'error']+=1
assert {k:v['n'] for k,v in out.items()}==dict(one=3,two=3,native=4,shown=4,words=6,examples=6,label=6)
print(out)
(p/'diagnostics.json').write_text(json.dumps(out,indent=2)+'\n')
