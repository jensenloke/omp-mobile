import itertools,json,random
from pathlib import Path
p=Path('pairguard')
rows=json.load(open('active/b/train.json'))
rng=random.Random(623)
names=[['battery percentage','remaining charge percent'],['charging status','charging state'],['plugged-in status','external power source'],['battery condition','battery health'],['battery temperature','battery temp'],['available storage','free disk space'],['used storage','occupied disk space'],['total storage capacity','full disk size']]
for line in (p/'train.txt').read_text().splitlines():
 for i,j in itertools.permutations(range(8),2):
  for a in range(2):
   x,y=names[i][a],rng.choice(names[j])
   for t,answer in zip(line.split('|'),[j,i,None],strict=True):
    roles=''.join(('R' if answer in (None,k) else 'M') if k in (i,j) else 'A' for k in range(8))
    rows.append(dict(q=t.replace('X',x).replace('Y',y),roles=roles,proposed=-1,partial=answer is None,contrast=True))
assert len(set(x['q'] for x in rows))==len(rows)==26856
(p/'b/train.json').write_text(json.dumps(rows))
