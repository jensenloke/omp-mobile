import json,numpy as np,collections,hashlib
from pathlib import Path
p=Path('selective')
read=lambda n:json.loads(Path(n+'.json').read_text())
def dump(n,x):(p/(n+'.json')).write_text(json.dumps(x))
def norm(s):return ''.join(c for c in s.lower() if c.isalnum())
r=read('contrast/results')
old=r['old']+r['rows']
orig=read('abstain/train')
meta=read('abstain/net')
def clean(x):return {k:x.get(k) for k in ('q','label','field')}
# Earlier question sets, split by collection rather than random row.
assert [norm(x['q']) for x in old[:617]]==[norm(x['q']) for x in read('capability/previous')]
cal=list(map(clean,old[617:1024]));val=list(map(clean,old[1024:]))
extra=[dict(q=x['q'],label='pass',decision='defer') for x in old[:617] if x['label']=='pass']
train=orig+extra
for s in [cal,val]:
 assert all(x['field'] for x in s if x['label']!='pass')
assert len(set(norm(x['q']) for x in train+cal+val))==len(train+cal+val)
for n,s in [('train',train),('cal',cal),('val',val),('audit',list(map(clean,old)))]:
 print(n,len(s),collections.Counter(x['label'] for x in s));dump(n,s)
dump('labels',[[ls.index(x[k]) if x.get(k) in ls else -100 for k,ls in zip(meta['tasks'],meta['labels'])] for x in train])
dump('initial',meta)
s=Path('contrast/tokenize.mjs').read_text().replace("'train','cal'","'train','cal','val'").replace("abstain/","selective/").replace("contrast/","selective/")
(p/'tokenize.mjs').write_text(s)
