"""Independent NumPy reconstruction of both prediction heads on exported models."""
import json,numpy as np,onnxruntime as ort
from pathlib import Path
p=Path('span')
def read(k):return json.loads((p/(k+'.json')).read_text())
def unit(x):return x/max(np.linalg.norm(x),1e-12)
pieces=read('pieces');dev=read('ids')[len(read('train')):]
out={}
for k in ['tagged','controlspan','tagged2','controlspan2']:
 path=p/k
 opt=ort.SessionOptions();opt.intra_op_num_threads=2
 session=ort.InferenceSession(str(path/'tuned.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
 w=np.fromfile(path/'net.bin','<f4').astype(float);W=np.fromfile(path/'tag.bin','<f4').astype(float)
 A,B,C,D=np.split(w,[384*128,385*128,385*128+128*26])
 def scores(x):return np.tanh(x@A.reshape(384,128)+B)@C.reshape(128,26)+D
 def pred(ids):
  i=np.array([ids],dtype=np.int64)
  x=session.run(None,dict(input_ids=i,attention_mask=np.ones_like(i),token_type_ids=np.zeros_like(i)))[0][0].astype(float)
  v=unit(x.sum(0));z=scores(v);s=[]
  if k.startswith('tagged'):
   r=x[1:-1]@W[:-1]+W[-1]
   u=unit((1/(1+np.exp(-r)))@x[1:-1])
   z[8:17]=scores(unit(.65*v+.35*u))[8:17]
   s=(np.flatnonzero(r>=0)+1).tolist()
  return z,s
 phone=read(k);js=[];token=[]
 for j in range(0,len(pieces),11):
  z,s=pred(pieces[j]);js.append(max(abs(z-phone['rows'][j][2:])));token.append(s==phone['spans'][j])
 orig=np.load(path/'logits.npy');est=np.array([pred(q)[0] for q in dev])
 d=out[k]=dict(samples=len(js),maxLogitDiff=max(js),identicalSpans=sum(token),devN=len(dev),devFP32vsInt8FieldAgreement=float(np.mean(orig[:,8:17].argmax(1)==est[:,8:17].argmax(1))))
 print(k,d,flush=True)
(p/'parity.json').write_text(json.dumps(out,indent=2))
