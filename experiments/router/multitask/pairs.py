from data import *
for base in ['classifier/train','classifier/cal','capability/train','capability/cal','multitask/train','multitask/cal','multitask/test']:seen.update(key(x['q']) for x in read(base+'.json'))
out=[]
for i,line in enumerate((p/'pairs.txt').read_text().splitlines()):
 f,pair=line.split(':')
 q,s=pair.split('|')
 if key(q) in seen or key(s) in seen:print('skipped',line);continue
 add(out,q,'ask',f)
 add(out,s,'state' if i<8 else 'deny' if i<12 else 'ask',f if i<12 else 'none')
print(len(out))
(p/'pairs.json').write_text(json.dumps(out))
