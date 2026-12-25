from pathlib import Path
import json
p=Path('reversal')
def base(f):return (Path('balanced')/f).read_text()
L=json.loads(base('locked.json'))
for k in ['swaploss','swapce','loss2','ce2']:L[k]=L['div4']
(p/'locked.json').write_text(json.dumps(L))
(p/'engine.mjs').write_text(base('engine.mjs').replace('const folder=',"const folder=['swaploss','swapce','loss2','ce2'].includes(k)?'reversal/':"))
for f in ['core.mjs','older.mjs','gate.py','freeze.sh','phone.sh','test.sh','speed.sh','speed.mjs']:
 s=base(f).replace('balanced/','reversal/').replace('focus,pairs,fields,seed2','swaploss,swapce,loss2,ce2')
 if f=='test.sh':
  s=s.replace('transfer/{simple','balanced/{focus,pairs,fields,seed2}/{net.bin,tuned.onnx} transfer/{simple').replace('ce2,prior','ce2,focus,pairs,fields,seed2,prior')
 if f=='phone.sh':s=s.replace('expanded focus div4 fields','swapce swaploss focus loss2 ce2 expanded div4 fields')
 if f=='speed.mjs':s=s.replace("'expanded','focus','fields','div4'","'swapce','swaploss','focus','expanded'")
 (p/f).write_text(s)
