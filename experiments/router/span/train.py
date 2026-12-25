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
 T=t.tensor(read('diverse'),device='cuda')
 base=load_file('base.safetensors')
 P={k:v.cuda().requires_grad_(k.startswith('encoder.')) for k,v in base.items() if k.startswith(('encoder.','embeddings.'))}
 params=[v for v in P.values() if v.requires_grad]
 lengths=[len(x) for x in read('initial')['labels']]
 w=t.from_numpy(np.fromfile('initial.bin',dtype='<f4')).cuda()
 A,B,C,D=[z.clone().requires_grad_() for z in t.split(w,[384*128,128,128*sum(lengths),sum(lengths)])]
 W=t.zeros(385,device='cuda',requires_grad=True)
 tags=t.tensor(read('tags'),device='cuda')
 loc=t.arange(L,device='cuda')[None,:]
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
  if method=='control':return v,None,None,None
  valid=mask & i.ne(101) & i.ne(102)
  raw=x@W[:-1]+W[-1]
  region=F.normalize((x*(raw.sigmoid()*valid).unsqueeze(-1)).sum(1),dim=1)
  return v,F.normalize(.65*v+.35*region,dim=1),raw,valid
 def scores(v):return (t.tanh(v@A.view(384,-1)+B)@C.view(128,-1)+D).split(lengths,dim=1)
 opt=t.optim.AdamW([{'params':params,'lr':1.2e-5},{'params':[A,B,C,D,W],'lr':.00065}],weight_decay=.01,fused=True)
 with t.no_grad():
  pass
 print('encoder params',sum(p.numel() for p in params),flush=True)
 start=time.time()
 for epoch in range(6):
  perm=t.randperm(N,device='cuda');tp=t.randperm(len(T),device='cuda')
  total=0;steps=0
  size=952
  blocks=t.cat([t.randperm(size,device='cuda') for _ in range(3)])[:149*5]
  extra=(5062+blocks[:,None]*4+t.arange(4,device='cuda')).flatten()
  ng=(len(Y)-8870)//4
  order=t.cat([t.randperm(ng,device='cuda') for _ in range(2)])[:149*5]
  rev=(8870+order[:,None]*4+t.arange(4,device='cuda')).flatten()
  for step,ii in enumerate(perm.split(32)):
   tri=T[tp[step*10:step*10+10]].flatten()
   supp=extra[step*20:(step+1)*20]
   ix=t.cat([tri,ii,supp,rev[step*20:(step+1)*20]]);yy=Y[ix]
   opt.zero_grad(set_to_none=True)
   factor=min(1,(epoch*149+step+1)/25)*max(.2,1-(epoch*149+step)/975)
   for g,lr in zip(opt.param_groups,[1.2e-5,.00065]):g['lr']=lr*factor
   with t.autocast('cuda',dtype=t.bfloat16):
    v,u,raw,valid=encode(I[ix],True)
   v=v.float()
   a,p,n=v[:30].reshape(10,3,-1).unbind(1)
   contrast=F.softplus(((a*n).sum(1)-(a*p).sum(1)+.12)/.09).mean()
   logits=scores(v)
   loss=0.
   if method=='tag':
    logits=list(logits)
    logits[2]=scores(u.float())[2]
    lo,hi=tags[ix[-20:]].unbind(1)
    truth=((loc>=lo[:,None])&(loc<hi[:,None])).float()
    bce=F.binary_cross_entropy_with_logits(raw[-20:].float(),truth,reduction='none')
    loss+=.8*(bce*(1+4*truth)*valid[-20:]).sum()/valid[-20:].sum()
   for j,(weight,z) in enumerate(zip([1,1,1,1,1,1,1.5],logits)):
    ce=F.cross_entropy(z,yy[:,j],ignore_index=-100,reduction='none')
    if j==6:ce=ce*t.where(yy[:,j]==0,float(cost),1.)
    loss+=weight*(ce[30:].mean() if method=='plain' else ce.mean())
   loss+=.5*contrast
   if True:
    # Increase field separation and keep the edited request close to the clean field prediction.
    fields=logits[2][-40:-20].reshape(5,4,-1)[:,:2]
    targets=yy[-40:-20,2].reshape(5,4)[:,:2]
    loss+=.8*F.cross_entropy(fields.flatten(0,1),targets.flatten())
    loss+=.15*F.kl_div(F.log_softmax(fields[:,1]/2,1),F.softmax(fields[:,0].detach()/2,1),reduction='batchmean')*4
   z=logits[2][-20:].reshape(5,4,-1)[:,:2]
   y=yy[-20:,2].reshape(5,4)[:,:2]
   loss+=.8*F.cross_entropy(z.flatten(0,1),y.flatten())
   if True:
    # Smooth penalty for putting probability mass on the same field on both sides.
    prob=F.softmax(z/2,dim=-1)
    collision=(prob[:,0]*prob[:,1]).sum(-1)
    # Both orientations must prefer their requested field over its rival.
    margins=(z.gather(2,y.unsqueeze(-1))-z.gather(2,y.flip(1).unsqueeze(-1))).squeeze(-1)
    loss+=.7*collision.mean()+.35*F.softplus(1.5-margins.min(dim=1).values).mean()
   loss.backward();t.nn.utils.clip_grad_norm_(params+[A,B,C,D,W],1.)
   opt.step();total+=loss.detach();steps+=1
   if step==0:print('step',epoch,loss.item(),t.cuda.max_memory_allocated(),flush=True)
  print('epoch',epoch+1,total.item()/steps,'seconds',time.time()-start,flush=True)
 with t.no_grad():
  batches=[encode(b) for b in I[len(Y):].split(32)]
  v=t.cat([b[0] for b in batches])
  zs=list(scores(v))
  if method=='tag':zs[2]=scores(t.cat([b[1] for b in batches]))[2]
  W.cpu().numpy().tofile(out+'/tag.bin')
  np.save(out+'/after.npy',v.cpu().numpy());np.save(out+'/logits.npy',t.cat(zs,1).cpu().numpy())
  delta=[(P[k].cpu()-base[k]).norm().item() for k in ['encoder.layer.'+str(l)+'.attention.self.query.weight' for l in range(6)]]
  print('query changes',delta,flush=True)
  assert min(delta)>0 and t.isfinite(v).all()
  save_file({k:v.cpu() for k,v in P.items() if v.requires_grad},out+'/encoder.safetensors')
  t.cat([A,B,C,D]).cpu().numpy().tofile(out+'/net.bin')
  json.dump(dict(device=t.cuda.get_device_name(),seconds=time.time()-start,peak=t.cuda.max_memory_allocated(),deltas=delta,epochs=6),open(out+'/run.json','w'))


for name,method,seed in [('tagged','tag',125),('controlspan','control',125),('tagged2','tag',218),('controlspan2','control',218)]:
 if not os.path.exists(name+'/run.json'):run(name,1,4,method,seed)
 gc.collect();t.cuda.empty_cache()
