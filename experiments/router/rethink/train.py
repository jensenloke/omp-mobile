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
 pair=method=='pair'
 # Three candidates per question, including both named fields when present.
 # The third and any remaining slots are sampled absent fields.
 Y=t.tensor([['RXMA'.index(x) for x in d['roles']] for d in rows],device='cuda')
 L=max(map(len,ids))+max(map(len,names))-1
 def pad(q):return q+[0]*(L-len(q))
 I=t.tensor([[pad(q+n[1:] if pair else q) for n in names] for q in ids],device='cuda')
 base=load_file('base.safetensors')
 parent='/prev/revised'
 base.update(load_file(parent+'/encoder.safetensors'))
 P={k:v.cuda().requires_grad_(k.startswith('encoder.')) for k,v in base.items() if k.startswith(('encoder.','embeddings.'))}
 params=[v for v in P.values() if v.requires_grad]
 nout=4 if pair else 32
 W=t.zeros(384,nout,device='cuda',requires_grad=True)
 B=t.zeros(nout,device='cuda',requires_grad=True)
 with t.no_grad():
  head=t.from_numpy(np.fromfile(parent+'/net.bin',dtype='<f4')).view(385,4)
  W.copy_(head[:-1]);B.copy_(head[-1])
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
  selected=(t.rand(Y.shape,device='cuda')+2*(Y!=3)).topk(3,dim=1).indices
  total=0;correct=0
  for step,ii in enumerate(order.split(size)):
   jj=selected[ii];gold=Y[ii[:,None],jj]
   inp=I[ii[:,None],jj].flatten(0,1) if pair else I[ii,0]
   frac=(epoch+step*size/len(rows))/epochs
   for g,lr in zip(opt.param_groups,[1e-5,.00075]):g['lr']=lr*min(1,frac*25+.04)*max(.15,1-frac)
   opt.zero_grad(set_to_none=True)
   with t.autocast('cuda',dtype=t.bfloat16):
    v=encode(inp,True)
   z=v.float()@W+B
   if pair:z=z.view(-1,3,4)
   else:z=z.view(-1,8,4).gather(1,jj[:,:,None].expand(-1,-1,4))
   loss=F.cross_entropy(z.flatten(0,1),gold.flatten())
   # Rank each requested candidate against the other two and a fixed no-read option.
   odds=z[:,:,0]-t.logsumexp(z[:,:,1:],dim=2)
   unique=(gold==0).sum(1)<=1
   target=t.where((gold==0).any(1),(gold==0).long().argmax(1),3)
   loss=loss+.85*F.cross_entropy(F.pad(odds,(0,1)),target,reduction='none').mul(unique).mean()
   loss.backward();t.nn.utils.clip_grad_norm_(params+[W,B],1.)
   opt.step();total+=loss.detach();correct+=(z.argmax(-1)==gold).sum()
  print(out,epoch,total.item()/(step+1),correct.item()/(3*len(rows)),time.time()-start,flush=True)
 with t.no_grad():
  assert t.isfinite(W).all()
  t.cat([W.flatten(),B]).cpu().numpy().tofile(out+'/net.bin')
  delta=[(P[k].cpu()-base[k]).norm().item() for k in ['encoder.layer.'+str(l)+'.attention.self.query.weight' for l in range(6)]]
  print('query changes',delta,flush=True)
  assert min(delta)>0 and t.isfinite(v).all()
  save_file({k:v.cpu() for k,v in P.items() if v.requires_grad},out+'/encoder.safetensors')
  json.dump(dict(device=t.cuda.get_device_name(),seconds=time.time()-start,peak=t.cuda.max_memory_allocated(),deltas=delta,epochs=epochs,method=method,seed=seed),open(out+'/run.json','w'))
for name,method,seed in [('resolve','pair',125),('resolve2','pair',218)]:
 if not os.path.exists(name+'/run.json'):run(name,1,4,method,seed)
 gc.collect();t.cuda.empty_cache()
