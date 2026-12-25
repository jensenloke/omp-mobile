from pathlib import Path
import json,hashlib,collections
import os
# Only analyze an explicitly selected, local OMP directory.
home=Path(os.environ['OMP_HISTORY_ROOT']).expanduser()
files=list((home/'agent/sessions').rglob('*.jsonl'))+list((home/'session-archive').rglob('*.jsonl'))
c=collections.Counter();seen=set()
for f in files:
 for line in f.open(errors='ignore'):
  try:r=json.loads(line)
  except:continue
  m=r.get('message',{})
  if not isinstance(m,dict) or m.get('role')!='user':continue
  c['turns']+=1
  a=m.get('content',[]);q=a if isinstance(a,str) else ' '.join(x.get('text','') for x in a if isinstance(x,dict))
  if len(q)>180 or not q.strip() or q in seen:continue
  seen.add(q);c['short']+=1
  if any(y in q.lower() for y in ['phone','mobile','battery','handset','android','oppo']) and any(x in q.lower() for x in ['batter','charg','disk','storage','space','plugged','juice','power left','gigs','percent','capacity','free gb','gb left','running low','how full']):
   print(str(r.get('timestamp',''))[:10],hashlib.sha256(line.encode()).hexdigest()[:12],q[:180]);c['topic']+=1
print(len(files),c)
