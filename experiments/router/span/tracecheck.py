"""Independent NumPy reconstruction of both prediction heads on exported models."""
import json,numpy as np
from pathlib import Path
p=Path('span')
def read(k):return json.loads((p/(k+'.json')).read_text())
def unit(x):return x/max(np.linalg.norm(x),1e-12)
pieces=read('pieces');dev=read('ids')[len(read('train')):]
out={}
for k in ['tagged','controlspan','tagged2','controlspan2']:
 path=p/k
 w=np.fromfile(path/'net.bin','<f4').astype(float);W=np.fromfile(path/'tag.bin','<f4').astype(float)
 A,B,C,D=np.split(w,[384*128,385*128,385*128+128*26])
 def scores(x):return np.tanh(x@A.reshape(384,128)+B)@C.reshape(128,26)+D
 phone=read(k)
 for source in ['mac','phone']:
  data=np.fromfile(path/(source+'.bin'),'<f4').reshape(-1,384)
  pos=0;token=[];field=[];js=[]
  for j in range(0,len(pieces),11):
   n=len(pieces[j]);x=data[pos:pos+n].astype(float);pos+=n
   v=unit(x.sum(0));z=scores(v);s=[]
   if k.startswith('tagged'):
    r=x[1:-1]@W[:-1]+W[-1]
    u=unit((1/(1+np.exp(-r)))@x[1:-1])
    z[8:17]=scores(unit(.65*v+.35*u))[8:17]
    s=(np.flatnonzero(r>=0)+1).tolist()
   js.append(max(abs(z-phone['rows'][j][2:])));token.append(s==phone['spans'][j])
   field.append(np.argmax(z[8:17])==np.argmax(phone['rows'][j][10:19]))
  assert pos==len(data)
  d=out[k+'-'+source]=dict(n=len(token),maxDiff=max(js),spanMatch=sum(token),fieldMatch=int(sum(field)))
  print(k,source,d)
  if source=='phone':assert all(token) and max(js)<.0001
(p/'tracecheck.json').write_text(json.dumps(out,indent=2))
