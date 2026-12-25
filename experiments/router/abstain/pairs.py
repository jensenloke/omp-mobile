from data import *
for base in ['classifier/train','classifier/cal','capability/cal','multitask/cal','abstain/train','abstain/cal','abstain/test']:seen.update(key(x['q']) for x in read(base+'.json'))
out=[]
for line in (p/'pairs.txt').read_text().splitlines():
 tags,words=line.split(':');f,kind=tags.split();a,b=words.split('|')
 if key(a) in seen or key(b) in seen:print('excluded',line);continue
 add(out,a,f)
 add(out,b,f,**({'steps':'multi','a':'other'} if kind=='multi' else {'target':'other'} if kind=='other' else {'time':kind}))
print(len(out));(p/'pairs.json').write_text(json.dumps(out))
