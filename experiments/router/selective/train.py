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
 N=4743;L=max(map(len,ids))
 I=t.tensor([v+[0]*(L-len(v)) for v in ids],device='cuda')
 T=t.tensor(read('hard' if hard else 'triples'),device='cuda')
 base=load_file('base.safetensors')
 P={k:v.cuda().requires_grad_(k.startswith('encoder.')) for k,v in base.items() if k.startswith(('encoder.','embeddings.'))}
 params=[v for v in P.values() if v.requires_grad]
 lengths=[len(x) for x in read('initial')['labels']]
 w=t.from_numpy(np.fromfile('initial.bin',dtype='<f4')).cuda()
 A,B,C,D=[z.clone().requires_grad_() for z in t.split(w,[384*128,128,128*sum(lengths),sum(lengths)])]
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
  return F.normalize((x*mask.unsqueeze(-1)).sum(1),dim=1)
 def scores(v):return (t.tanh(v@A.view(384,-1)+B)@C.view(128,-1)+D).split(lengths,dim=1)
 opt=t.optim.AdamW([{'params':params,'lr':1.2e-5},{'params':[A,B,C,D],'lr':.00065}],weight_decay=.01,fused=True)
 with t.no_grad():
  pass
 print('encoder params',sum(p.numel() for p in params),flush=True)
 start=time.time()
 for epoch in range(4):
  perm=t.randperm(N,device='cuda');tp=t.randperm(len(T),device='cuda')
  total=0;steps=0
  for step,ii in enumerate(perm.split(32)):
   tri=T[tp[step*10:step*10+10]].flatten()
   ix=t.cat([tri,ii]);yy=Y[ix]
   opt.zero_grad(set_to_none=True)
   factor=min(1,(epoch*149+step+1)/25)*max(.2,1-(epoch*149+step)/650)
   for g,lr in zip(opt.param_groups,[1.2e-5,.00065]):g['lr']=lr*factor
   with t.autocast('cuda',dtype=t.bfloat16):
    v=encode(I[ix],True)
   v=v.float()
   a,p,n=v[:30].reshape(10,3,-1).unbind(1)
   contrast=F.softplus(((a*n).sum(1)-(a*p).sum(1)+.12)/.09).mean()
   logits=scores(v)
   loss=0.
   for j,(weight,z) in enumerate(zip([1,1,1,1,1,1,1.5],logits)):
    ce=F.cross_entropy(z,yy[:,j],ignore_index=-100,reduction='none')
    if j==6:ce=ce*t.where(yy[:,j]==0,float(cost),1.)
    loss+=weight*(ce[30:].mean() if method=='plain' else ce.mean())
   if method=='triplet':loss+=.5*contrast
   if method=='batch':
    # Multi-negative margin with all hard negatives in the batch
    pos=(a*p).sum(1,keepdim=True)
    loss+=.5*F.cross_entropy(t.cat((pos-.10,a@n.T),1)/.085,t.zeros(len(a),dtype=t.long,device='cuda'))
   loss.backward();t.nn.utils.clip_grad_norm_(params+[A,B,C,D],1.)
   opt.step();total+=loss.detach();steps+=1
   if step==0:print('step',epoch,loss.item(),t.cuda.max_memory_allocated(),flush=True)
  print('epoch',epoch+1,total.item()/steps,'seconds',time.time()-start,flush=True)
 with t.no_grad():
  v=t.cat([encode(b) for b in I[len(Y):].split(32)]);np.save(out+'/after.npy',v.cpu().numpy());np.save(out+'/logits.npy',t.cat(scores(v),1).cpu().numpy())
  delta=[(P[k].cpu()-base[k]).norm().item() for k in ['encoder.layer.'+str(l)+'.attention.self.query.weight' for l in range(6)]]
  print('query changes',delta,flush=True)
  assert min(delta)>0 and t.isfinite(v).all()
  save_file({k:v.cpu() for k,v in P.items() if v.requires_grad},out+'/encoder.safetensors')
  t.cat([A,B,C,D]).cpu().numpy().tofile(out+'/net.bin')
  json.dump(dict(device=t.cuda.get_device_name(),seconds=time.time()-start,peak=t.cuda.max_memory_allocated(),deltas=delta,epochs=4),open(out+'/run.json','w'))

configs=[('plain',0,1,'plain'),('sample',0,1,'none'),('original',0,1,'triplet'),('cost4',0,4,'triplet'),('cost12',0,12,'triplet'),('hard',1,1,'triplet'),('hard4',1,4,'triplet'),('hard12',1,12,'triplet'),('batch',1,1,'batch'),('batch4',1,4,'batch'),('hardce',1,4,'none')]
for name,hard,cost,method in configs:
 if os.path.exists(name+'/run.json'):continue
 run(name,hard,cost,method,125)
 gc.collect();t.cuda.empty_cache()
