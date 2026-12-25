import ctypes as c
lib=c.CDLL('libcuda.so.1')
ctx=c.c_void_p()
assert lib.cuInit(0)==0 and lib.cuDevicePrimaryCtxRetain(c.byref(ctx),0)==0
import torch as t, torch.nn.functional as F, json,time,numpy as np
from safetensors.torch import load_file,save_file
import os,gc
def run(out,hard,cost,method,seed):
 print('RUN',out,flush=True)
 os.makedirs(out,exist_ok=True)
 t.manual_seed(seed)
 t.set_num_threads(2)
 t.cuda.set_per_process_memory_fraction(.014)
 print('device',t.cuda.get_device_name(),t.cuda.mem_get_info(),flush=True)
 def read(f):return json.load(open(f+'.json'))
 ids=read('ids')
 Y=t.tensor(read('labels'),device='cuda')
 N=len(Y);L=max(map(len,ids))
 I=t.tensor([v+[0]*(L-len(v)) for v in ids],device='cuda')

 base=load_file('base.safetensors')
 parent=load_file('/prev/encoder.safetensors')
 base.update(parent)
 P={k:v.cuda().requires_grad_(k.startswith('encoder.') and method=='tune') for k,v in base.items() if k.startswith(('encoder.','embeddings.'))}
 params=[v for v in P.values() if v.requires_grad]
 lengths=[5,3,9,2,3,2,2]
 w=t.from_numpy(np.fromfile('/prev/net.bin',dtype='<f4')).cuda()
 A,B,C,D=[z.clone().requires_grad_(method=='tune') for z in t.split(w,[384*128,128,128*26,26])]
 W=t.zeros(384,3,device='cuda',requires_grad=True)
 U=t.zeros(3,device='cuda',requires_grad=True)
 def encode(i,train=False):
  mask=i.ne(0)
  def norm(x,k):return F.layer_norm(x,(384,),P[k+'.weight'],P[k+'.bias'],1e-12)
  def linear(x,k):return F.linear(x,P[k+'.weight'],P[k+'.bias'])
  def drop(x):return F.dropout(x,.05,train)
  x=norm(P['embeddings.word_embeddings.weight'][i]+P['embeddings.position_embeddings.weight'][:L]+P['embeddings.token_type_embeddings.weight'][0],'embeddings.LayerNorm')
  for l in range(6):
   b='encoder.layer.'+str(l)+'.'
   q,k,v=[linear(x,b+'attention.self.'+f).reshape(len(i),L,12,32).transpose(1,2) for f in ['query','key','value']]
   z=F.scaled_dot_product_attention(q,k,v,attn_mask=mask[:,None,None,:]).transpose(1,2).reshape(len(i),L,384)
   x=norm(x+drop(linear(z,b+'attention.output.dense')),b+'attention.output.LayerNorm')
   z=linear(F.gelu(linear(x,b+'intermediate.dense')),b+'output.dense')
   x=norm(x+drop(z),b+'output.LayerNorm')
  v=F.normalize((x*mask.unsqueeze(-1)).sum(1),dim=1)
  return v
 def scores(v):return (t.tanh(v@A.view(384,-1)+B)@C.view(128,-1)+D).split(lengths,dim=1)

 opt=t.optim.AdamW([{'params':params+[A,B,C,D],'lr':7e-6},{'params':[W,U],'lr':.006}],weight_decay=.01,fused=True)
 start=time.time();epochs=3
 for epoch in range(epochs):
  t.manual_seed(seed*10+epoch)
  total=0;correct=0
  for step,ix in enumerate(t.randperm(N,device='cuda').split(64)):
   yy=Y[ix];frac=(epoch+step*64/N)/epochs
   for g,lr in zip(opt.param_groups,[7e-6,.006]):g['lr']=lr*min(1,.06+frac*25)*max(.15,1-frac)
   opt.zero_grad(set_to_none=True)
   with t.autocast('cuda',dtype=t.bfloat16):v=encode(I[ix],True)
   v=v.float();flag=v@W+U
   loss=1.5*F.cross_entropy(flag,yy[:,7])
   if method=='tune':
    for j,(z,weight) in enumerate(zip(scores(v),[1,1,1.5,1,1,1,1.5])):
     ce=F.cross_entropy(z,yy[:,j],ignore_index=-100,reduction='none')
     if j==6:ce=ce*t.where(yy[:,j]==0,4.,1.)
     loss+=weight*ce.mean()
   loss.backward();t.nn.utils.clip_grad_norm_(params+[A,B,C,D,W,U],1.);opt.step()
   total+=loss.detach();correct+=(flag.argmax(1)==yy[:,7]).sum()
  print(out,epoch,total.item()/(step+1),correct.item()/N,time.time()-start,flush=True)
 with t.no_grad():
  delta=[(P[k].cpu()-base[k]).norm().item() for k in ['encoder.layer.'+str(l)+'.attention.self.query.weight' for l in range(6)]]
  assert t.isfinite(W).all() and (min(delta)>0 if method=='tune' else max(delta)==0)
  if method=='tune':save_file({k:P[k].cpu() for k in parent},out+'/encoder.safetensors')
  t.cat([W.flatten(),U]).cpu().numpy().tofile(out+'/flag.bin')
  t.cat([A,B,C,D]).cpu().numpy().tofile(out+'/net.bin')
  json.dump(dict(device=t.cuda.get_device_name(),seconds=time.time()-start,peak=t.cuda.max_memory_allocated(),deltas=delta,epochs=epochs,method=method,seed=seed),open(out+'/run.json','w'))
for name,method,seed in [('intent','tune',125),('frozen','head',125),('intent2','tune',218)]:
 if not os.path.exists(name+'/run.json'):run(name,1,4,method,seed)
 gc.collect();t.cuda.empty_cache()
