from pathlib import Path
import json,numpy as np
p=Path('contrast')
read=lambda f:json.loads(Path(f).read_text())
train,cal=[read('abstain/'+n+'.json') for n in ['train','cal']]
meta=read('abstain/net.json')
x=np.fromfile('abstain/features.bin',dtype='<f4').reshape(-1,384)[:len(train)]
rng=np.random.default_rng(574)
triples=[]
for f in meta['labels'][2]:
 anchors=[i for i,r in enumerate(train) if r['decision']=='read' and r['field']==f]
 if not anchors:continue
 neg=[i for i,r in enumerate(train) if r['decision']=='defer']
 hard=np.argsort(-(x[anchors]@x[neg].T),axis=1)[:,:5]
 for i,row in zip(anchors,hard):
  for j in row[:3]:
   pos=int(rng.choice(anchors))
   while pos==i:pos=int(rng.choice(anchors))
   triples.append([i,pos,neg[j]])
print(len(triples),len(set(x[2] for x in triples)))
(p/'triples.json').write_text(json.dumps(triples))
(p/'labels.json').write_text(json.dumps([[ls.index(r[k]) if r[k] is not None else -100 for k,ls in zip(meta['tasks'],meta['labels'])] for r in train]))
(p/'initial.json').write_text(json.dumps(meta))
s=Path('classifier/encoder.mjs').read_text()
(p/'tokenize.mjs').write_text("import fs from 'node:fs'\n"+s[s.index(' const vocab'):s.index(' const session')]+s[s.index(' async function embed'):s.index('  const tensor')]+"""  return ids
}
const ids=[]
for(const name of ['train','cal'])for(const {q} of JSON.parse(fs.readFileSync('abstain/'+name+'.json')))ids.push(await embed(q))
console.log(ids.length,Math.max(...ids.map(a=>a.length)))
fs.writeFileSync('contrast/ids.json',JSON.stringify(ids))
""")
