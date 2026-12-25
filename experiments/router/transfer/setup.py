import json
from pathlib import Path
p=Path('transfer')
L=json.load(open('selective/locked.json'))
for k in ['expanded','replicate','repeat','simple']:L[k]=L['div4']
(p/'locked.json').write_text(json.dumps(L))
s=Path('selective/engine.mjs').read_text().replace("const [file,path]=", "const folder=['expanded','repeat','simple','replicate'].includes(k)?'transfer/':'selective/'\n const [file,path]=").replace("'selective/'+k","folder+k").replace("'./encoder.mjs'","'../selective/encoder.mjs'")
(p/'engine.mjs').write_text(s)
s=Path('variations/core.mjs').read_text().replace('variations/','transfer/').replace("dir='selective/'","dir='transfer/'").replace('../selective/engine.mjs','./engine.mjs')
(p/'core.mjs').write_text(s)
(p/'older.mjs').write_text(Path('variations/older.mjs').read_text().replace('variations/','transfer/'))
