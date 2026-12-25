import json
from pathlib import Path
p=Path('balanced')
def old(f):return (Path('transfer')/f).read_text()
L=json.loads(old('locked.json'))
for k in ['focus','fields','pairs','seed2']:L[k]=L['div4']
(p/'locked.json').write_text(json.dumps(L))
(p/'engine.mjs').write_text(old('engine.mjs').replace('const folder=',"const folder=['focus','fields','pairs','seed2'].includes(k)?'balanced/':"))
for file in ['gate.py','core.mjs','older.mjs','freeze.sh','test.sh','phone.sh']:
 s=old(file).replace('transfer/','balanced/').replace('simple,repeat,expanded,replicate','focus,pairs,fields,seed2')
 if file=='test.sh':s=s.replace('selective/{initial','transfer/{simple,repeat,expanded,replicate}/{net.bin,tuned.onnx} selective/{initial').replace('prior,contrast,plain','focus,pairs,fields,seed2,prior,contrast,plain')
 if file=='phone.sh':s=s.replace('div4 expanded cost4 repeat prior simple contrast replicate','expanded focus div4 fields cost4 pairs prior seed2 repeat simple contrast replicate')
 (p/file).write_text(s)
