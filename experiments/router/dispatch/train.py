"""Fine-tune all six MiniLM blocks on whole-request/candidate pairs. No test data."""
import ctypes as c
lib=c.CDLL('libcuda.so.1')
ctx=c.c_void_p()
assert lib.cuInit(0)==0 and lib.cuDevicePrimaryCtxRetain(c.byref(ctx),0)==0
import torch as t, torch.nn.functional as F, json,time,numpy as np
from safetensors.torch import load_file,save_file
import pathlib,gc,random,os
t.set_num_threads(2)
t.cuda.set_per_process_memory_fraction(.012)
inp=json.load(open('tokens.json'))
rows,names=inp['rows'],inp['names']
base=load_file('base.safetensors')
print('device',t.cuda.get_device_name(),t.cuda.mem_get_info(),'torch',t.__version__,flush=True)
def run(seed):
 out=pathlib.Path('s'+str(seed));out.mkdir()
 rng=random.Random(seed);t.manual_seed(seed);t.cuda.reset_peak_memory_stats()
 P={k:v.cuda().requires_grad_(k.startswith('encoder.')) for k,v in base.items() if k.startswith(('encoder.','embeddings.'))}
 params=[v for v in P.values() if v.requires_grad]
 W=(t.randn(384,3,device='cuda')*.015).requires_grad_(True)
 B=t.zeros(3,device='cuda',requires_grad=True)
 def encode(i,train=False):
  L=i.shape[1];mask=i.ne(0)
  def norm(x,k):return F.layer_norm(x,(384,),P[k+'.weight'],P[k+'.bias'],1e-12)
  def linear(x,k):return F.linear(x,P[k+'.weight'],P[k+'.bias'])
  def drop(x):return F.dropout(x,.08,train)
  x=norm(P['embeddings.word_embeddings.weight'][i]+P['embeddings.position_embeddings.weight'][:L]+P['embeddings.token_type_embeddings.weight'][0],'embeddings.LayerNorm')
  for l in range(6):
   b='encoder.layer.'+str(l)+'.'
   q,k,v=[linear(x,b+'attention.self.'+f).reshape(len(i),L,12,32).transpose(1,2) for f in ['query','key','value']]
   z=F.scaled_dot_product_attention(q,k,v,attn_mask=mask[:,None,None,:]).transpose(1,2).reshape(len(i),L,384)
   x=norm(x+drop(linear(z,b+'attention.output.dense')),b+'attention.output.LayerNorm')
   z=linear(F.gelu(linear(x,b+'intermediate.dense')),b+'output.dense')
   x=norm(x+drop(z),b+'output.LayerNorm')
  return F.normalize((x*mask.unsqueeze(-1)).sum(1),dim=1)
 # Two claims per question. The actual tool faces the closest competing tool.
 # A rejected request must reject both. No manually coded confusable-tool map.
 def makebatch(indices,epoch):
  pairs=[];ys=[]
  for idx in indices:
   tokens,k,distractors=rows[idx]
   if k>=0:
    a,b=k,(distractors[0] if epoch%2==0 else rng.choice(distractors[:3]))
    ys.extend((0,1))
   else:
    a,b=distractors[0],rng.choice(distractors[1:3])
    ys.extend((2,2))
   pairs.extend((tokens+names[a][1:],tokens+names[b][1:]))
  m=max(map(len,pairs))
  return t.tensor([s+[0]*(m-len(s)) for s in pairs],device='cuda'),t.tensor(ys,device='cuda')
 opt=t.optim.AdamW([{'params':params,'lr':2.4e-5},{'params':[W,B],'lr':.0012}],weight_decay=.01,fused=True)
 start=time.time();epochs=4;size=24;curve=[]
 for epoch in range(epochs):
  indices=list(range(len(rows)));rng.shuffle(indices)
  total=0;ok=0
  for j in range(0,len(indices),size):
   ids,y=makebatch(indices[j:j+size],epoch)
   frac=(epoch+j/len(rows))/epochs
   for g,lr in zip(opt.param_groups,[2.4e-5,.0012]):g['lr']=lr*min(1,.1+frac*14)*max(.12,1-frac)
   opt.zero_grad(set_to_none=True)
   with t.autocast('cuda',dtype=t.bfloat16):v=encode(ids,True)
   z=(v.float()*12)@W+B
   # class 0 approves, class 1 requires a different tool, class 2 means no single read.
   pos=(y[::2]==0).float()
   diff=z[:,0]-t.logsumexp(z[:,1:],1)
   contrast=(F.softplus(1.-diff[::2]+diff[1::2])*pos).sum()/pos.sum().clamp(min=1)
   loss=F.cross_entropy(z,y)+.25*contrast
   loss.backward();t.nn.utils.clip_grad_norm_(params+[W,B],1.)
   opt.step();total+=loss.detach()*len(y);ok+=(z.argmax(1)==y).sum()
  curve.append(dict(epoch=epoch+1,loss=total.item()/(2*len(rows)),accuracy=ok.item()/(2*len(rows))))
  print(seed,curve[-1],round(time.time()-start,2),flush=True)
 with t.no_grad():
  assert t.isfinite(W).all() and t.isfinite(B).all()
  t.cat([(W*12).flatten(),B]).cpu().numpy().astype('<f4').tofile(out/'net.bin')
  delta=[(P[k].cpu()-base[k]).norm().item() for k in ['encoder.layer.'+str(l)+'.attention.self.query.weight' for l in range(6)]]
  assert min(delta)>0 and all(t.isfinite(v).all() for v in params)
  save_file({k:v.cpu() for k,v in P.items() if v.requires_grad},out/'encoder.safetensors')
  sample,y=makebatch(list(range(24)),0)
  check=encode(sample)*12@W+B
  json.dump(dict(ids=sample.tolist(),scores=check.tolist()),open(out/'parity.json','w'))
  report=dict(device=t.cuda.get_device_name(),seconds=time.time()-start,peak=t.cuda.max_memory_allocated(),deltas=delta,epochs=epochs,seed=seed,n=len(rows),curve=curve)
  json.dump(report,open(out/'run.json','w'),indent=2)
  print('done',seed,report['peak'],delta,flush=True)
for seed in (827,937):
 run(seed)
 gc.collect();t.cuda.empty_cache()
