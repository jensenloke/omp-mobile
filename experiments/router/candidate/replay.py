import json,numpy as np
from pathlib import Path
p=Path('candidate');out={}
for k in ['cross','cross2','jointrole','jointrole2']:
 n=4 if k.startswith('cross') else 32
 W=np.fromfile(p/k/'net.bin','<f4').reshape(385,n).astype(float)
 X=np.fromfile(p/k/'phone.bin','<f8').reshape(-1,384)
 assert np.max(abs(np.linalg.norm(X,axis=1)-1))<1e-6
 z=(X@W[:-1]+W[-1]).reshape(-1,8,4)
 ref=np.array(json.load(open(p/(k+'.json')))['roles'][::17]).reshape(-1,8,4)
 assert len(z)==len(ref)==100
 diff=np.max(abs(z-ref))
 assert (z.argmax(2)==ref.argmax(2)).all() and diff<1e-5
 out[k]=dict(roles=len(z)*8,maxDiff=float(diff))
print(out);(p/'replay.json').write_text(json.dumps(out))
