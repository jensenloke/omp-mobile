"""Private input-only plans. The permission flag is independent of text."""
from pathlib import Path
import json,random,hashlib
p=Path('dispatch')
modes=['original','flat','rules','mini','hybrid','hierarchy','shortlist','demonstrated','veto','tuned','adaptive']
def plan(split):
 rows=json.loads((p/'blind'/(split+'.json')).read_text())
 rng=random.Random(9321007)
 pairs=[(size,i) for size in [2,10,20] for i,r in enumerate(rows) if r['min']<=size]
 rng.shuffle(pairs)
 def job(s,i,m):
  a=rows[i]
  assert type(a['denied']) is bool
  return dict(q=a['q'],denied=a['denied'],i=i,size=s,mode=m,style='full')
 if split=='live':
  assert len(pairs)==62
  shifts={k:n%len(modes) for n,k in enumerate(pairs)}
  methods=list(modes);rng.shuffle(methods)
  tasks=[]
  for j in range(len(modes)):
   rng.shuffle(pairs)
   tasks.extend(job(s,i,methods[(shifts[s,i]+j)%len(modes)]) for s,i in pairs)
  assert len(tasks)==682
 else:
  tasks=[job(s,i,m) for s,i in pairs for m in (modes if rows[i]['denied'] else ['mini','rules','tuned','second','veto'])]
  rng.shuffle(tasks)
 name=split+'-jobs.json'
 (p/name).write_text(json.dumps(tasks,ensure_ascii=False))
 (p/(split+'-jobs.sha256')).write_text(hashlib.sha256((p/name).read_bytes()).hexdigest()+'  dispatch/'+name+'\n')
 print(split,len(tasks))
if __name__=='__main__':
 for k in ('live','large'):plan(k)
