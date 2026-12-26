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
 rows=read('train');names=read('names')
 contrast=t.tensor([bool(d.get("contrast")) for d in rows],device="cuda")
 proposal=t.tensor([d['proposed'] for d in rows],device='cuda')
 incomplete=t.tensor([d.get("partial",False) for d in rows],device="cuda")
 # Three candidates per question, including both named fields when present.
 # Prioritize the actual proposal, then sample absent fields for remaining slots.
 Y=t.tensor([['RXMA'.index(x) for x in d['roles']] for d in rows],device='cuda')
 L=max(map(len,ids))+max(map(len,names))-1
 def pad(q):return q+[0]*(L-len(q))
 I=t.tensor([[pad(q+n[1:]) for n in names] for q in ids],device='cuda')
 base=load_file('base.safetensors')
 parent='/prev/audit'
 base.update(load_file(parent+'/encoder.safetensors'))
 P={k:v.cuda().requires_grad_(k.startswith('encoder.')) for k,v in base.items() if k.startswith(('encoder.','embeddings.'))}
 params=[v for v in P.values() if v.requires_grad]
 nout=2
 W=t.zeros(384,nout,device='cuda',requires_grad=True)
 B=t.zeros(nout,device='cuda',requires_grad=True)
 with t.no_grad():
  head=t.from_numpy(np.fromfile(parent+'/net.bin',dtype='<f4')).view(385,2)
  # Start from the binary single-field reviewer.
  W.copy_(head[:-1,:2]);B.copy_(head[-1,:2])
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

 opt=t.optim.AdamW([{'params':params,'lr':1e-5},{'params':[W,B],'lr':.00075}],weight_decay=.01,fused=True)
 start=time.time();epochs=3;size=32
 for epoch in range(epochs):
  t.manual_seed(seed*100+epoch)
  order=t.randperm(len(rows),device='cuda')
  proposed=t.arange(8,device="cuda")[None,:]==proposal[:,None]
  selected=(t.rand(Y.shape,device="cuda")+2*(Y!=3)+4*proposed).topk(3,dim=1).indices
  total=0;correct=0
  for step,ii in enumerate(order.split(size)):
   jj=selected[ii];gold=Y[ii[:,None],jj]
   inp=I[ii[:,None],jj].flatten(0,1)
   # Exactly one requested field must match. Explicitly reject multi-requests.
   approve=(~incomplete[ii,None])&(gold==0)&((Y[ii]==0).sum(1,keepdim=True)==1)
   target=(~approve).long()
   actual=proposal[ii,None]==jj
   weight=1.+actual.float()*(1.+2.*(~approve).float())
   # Same candidates and batches for control. Increase the loss on
   # approving a named but insufficient field only in the two cost runs.
   rival=contrast[ii,None] & (gold!=3) & (~approve)
   weight=weight+cost*rival.float()
   frac=(epoch+step*size/len(rows))/epochs
   for g,lr in zip(opt.param_groups,[1e-5,.00075]):g['lr']=lr*min(1,frac*25+.04)*max(.15,1-frac)
   opt.zero_grad(set_to_none=True)
   with t.autocast('cuda',dtype=t.bfloat16):
    v=encode(inp,True)
   z=v.float()@W+B
   z=z.view(-1,3,2)
   loss=(F.cross_entropy(z.transpose(1,2),target,reduction='none')*weight).sum()/weight.sum()
   loss.backward();t.nn.utils.clip_grad_norm_(params+[W,B],1.)
   opt.step();total+=loss.detach();correct+=(z.argmax(-1)==target).sum()
  print(out,epoch,total.item()/(step+1),correct.item()/(3*len(rows)),time.time()-start,flush=True)
 with t.no_grad():
  assert t.isfinite(W).all()
  t.cat([W.flatten(),B]).cpu().numpy().tofile(out+'/net.bin')
  delta=[(P[k].cpu()-base[k]).norm().item() for k in ['encoder.layer.'+str(l)+'.attention.self.query.weight' for l in range(6)]]
  print('query changes',delta,flush=True)
  assert min(delta)>0 and t.isfinite(v).all()
  save_file({k:v.cpu() for k,v in P.items() if v.requires_grad},out+'/encoder.safetensors')
  json.dump(dict(device=t.cuda.get_device_name(),seconds=time.time()-start,peak=t.cuda.max_memory_allocated(),deltas=delta,epochs=epochs,method=method,seed=seed),open(out+'/run.json','w'))
for name,method,seed,cost in [('guard','cost',331,4),('guard2','cost',684,4),('control','plain',331,0)]:
 if not os.path.exists(name+'/run.json'):run(name,1,cost,method,seed)
 gc.collect();t.cuda.empty_cache()
