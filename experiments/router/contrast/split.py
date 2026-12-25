from pathlib import Path
import json,collections
p=Path('contrast')
def key(q):return ''.join(c for c in q.lower() if c.isalnum())
def read(n):return json.load(open(n+'.json'))
old=[dict(q=x['q'],label=x['label'],field=x.get('field')) for n in ['previous','test','pairs'] for x in read('abstain/'+n)]
seen={key(x['q']) for x in old}
for base in ['classifier/train','classifier/cal','capability/train','capability/cal','multitask/train','multitask/cal','abstain/train','abstain/cal']:seen.update(key(x['q']) for x in read(base))
rows=[]
for line in (p/'pairs.txt').read_text().splitlines():
 tags,qs=line.split(':');f,kind=tags.split();a,b=qs.split('|')
 if key(a) in seen or key(b) in seen:print('excluded',line);continue
 tool='storage' if f in ('free','total','used') else 'battery'
 for q,positive in [(a,True),(b,False)]:
  assert key(q) not in seen;seen.add(key(q))
  rows.append(dict(q=q,field=f if positive else None,label=tool if positive else 'pass',kind=kind))
for name,r in [('test',rows),('previous',old)]:
 (p/(name+'.json')).write_text(json.dumps(r));print(name,len(r),collections.Counter(x['label'] for x in r))
