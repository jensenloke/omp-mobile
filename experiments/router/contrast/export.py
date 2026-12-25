import numpy as np,onnx,onnxruntime as ort,json
from onnx import numpy_helper as nh
from safetensors.numpy import load_file
from pathlib import Path
p=Path('contrast')
m=onnx.load('model_qint8_arm64.onnx')
a=load_file(p/'encoder.safetensors');base=load_file(p/'base.safetensors')
t={x.name:x for x in m.graph.initializer}
def write(name,value):
 new=nh.from_array(np.asarray(value),name=name)
 assert new.dims==t[name].dims and new.data_type==t[name].data_type
 t[name].CopyFrom(new)
done=set()
for k,v in a.items():
 if k in t:
  assert np.allclose(nh.to_array(t[k]),base[k],atol=.00001)
  write(k,v);done.add(k)
for node in m.graph.node:
 if node.op_type!='MatMulInteger' or node.input[1] not in t:continue
 name=node.input[1].removesuffix('_quantized')
 k='.'.join(node.name.split('/')[1:-1])+'.weight'
 assert k in a and k not in done
 w=a[k].T
 assert np.max(np.abs(nh.to_array(t[node.input[1]])*nh.to_array(t[name+'_scale'])-base[k].T)/nh.to_array(t[name+'_scale']))<.5001
 scale=np.maximum(np.abs(w).max(0)/127,1e-12)
 write(name+'_scale',scale);write(node.input[1],np.rint(w/scale).clip(-127,127).astype('int8'))
 assert not np.any(nh.to_array(t[name+'_zero_point']))
 done.add(k)
assert done==set(a) and len(done)==96
onnx.checker.check_model(m)
onnx.save(m,p/'tuned.onnx')
meta=json.load(open('abstain/net.json'));cal=json.load(open('abstain/cal.json'));ids=json.load(open(p/'ids.json'))[-len(cal):]
def encode(file):
 opt=ort.SessionOptions();opt.intra_op_num_threads=2
 session=ort.InferenceSession(str(file),opt,providers=['CPUExecutionProvider'])
 xs=[]
 for seq in ids:
  i=np.array([seq],dtype=np.int64)
  z=session.run(None,dict(input_ids=i,attention_mask=np.ones_like(i),token_type_ids=np.zeros_like(i)))[0][0].mean(0)
  xs.append(z/np.linalg.norm(z))
 return np.stack(xs)
for file,out in [('model_qint8_arm64.onnx','before'),(p/'tuned.onnx','after')]:
 x=encode(file);s=(x*np.load(p/(out+'.npy'))).sum(1)
 print(out,'cosine',float(s.mean()),float(s.min()));assert s.mean()>.98
w=np.fromfile(p/'net.bin',dtype='<f4');h=meta['h'];d=sum(map(len,meta['labels']))
z=np.tanh(x@w[:h*384].reshape(384,h)+w[h*384:h*385])@w[h*385:-d].reshape(h,d)+w[-d:]
ps=[]
for l in np.split(z,np.cumsum(list(map(len,meta['labels'])))[:-1],axis=1):
 b=np.exp(l-l.max(1,keepdims=True));ps.append(b/b.sum(1,keepdims=True))
def evaluate(t):
 good=bad=0
 for i,r in enumerate(cal):
  act,tool,f,target,time,steps,decision=[ls[pr[i].argmax()] for ls,pr in zip(meta['labels'],ps)]
  if (act,target,time,steps)!=('ask','phone','now','single') or tool=='pass' or f=='none' or min(pr[i].max() for pr in ps[:-1])<.60 or ps[-1][i,1]<t:continue
  if r['label']==tool and r['field']==f:good+=1
  else:bad+=1
 return bad,-good
meta['threshold']=min([i/1000 for i in range(900,1000)],key=lambda v:(*evaluate(v),v))
print(meta['threshold'],evaluate(meta['threshold']),evaluate(.994))
(p/'net.json').write_text(json.dumps(meta));(p/'expected.json').write_text(json.dumps(np.hstack(ps).tolist()))
