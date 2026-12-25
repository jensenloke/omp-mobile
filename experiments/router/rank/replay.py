from pathlib import Path
import numpy as np,json
p=Path('rank');out={}
for k in ['ranker','nonece','ranker2','nonece2']:
 w=np.fromfile(p/k/'net.bin','<f4').astype(float)
 A,B,C,D=np.split(w,[384*128,385*128,385*128+128*26])
 x=np.fromfile(p/k/'phone.bin','<f4').astype(float).reshape(-1,384)
 z=np.tanh(x@A.reshape(384,128)+B)@C.reshape(128,26)+D
 phone=json.load(open(p/(k+'.json')))['rows'][::11]
 orig=np.array([r[2:] for r in phone])
 assert len(x)==155 and np.max(abs(z-orig))<.00001
 assert np.array_equal(z[:,8:17].argmax(1),orig[:,8:17].argmax(1))
 out[k]=dict(n=len(x),maxDiff=float(np.max(abs(z-orig))))
print(out)
(p/'replay.json').write_text(json.dumps(out))
