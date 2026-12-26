"""Train two independent small heads on frozen MiniLM features. No prompt parsing."""
import json, pathlib, sys, platform, time
import numpy as np
import torch as t
import torch.nn.functional as F
from torch import nn
t.set_num_threads(2)
t.set_num_interop_threads(1)
print('Environment',platform.machine(),platform.system(),t.__version__,t.get_num_threads(),'CPU',flush=True)
def read(k): return json.load(open(k+'.json'))
labels=read('labels')
assert len(labels)==21 and len(set(labels))==len(labels)
def load(split):
 rows=read(split)
 x=t.from_numpy(np.fromfile(split+'.f32',dtype='<f4').reshape(len(rows),384))
 y=t.tensor([labels.index(d['target']) for d in rows])
 assert (x.norm(dim=-1)-1).abs().max()<1e-5 and len(set(y.tolist()))==21
 return rows,x,y
train,x,y=load('train')
dev,xd,yd=load('dev')
assert not set(d['q'] for d in train).intersection(d['q'] for d in dev)
def build(n):
 return nn.Sequential(nn.Linear(384,96),nn.Tanh(),nn.Dropout(0.10),nn.Linear(96,n))
def fit(seed,verifier):
 t.manual_seed(seed+int(verifier)*1000)
 net=build(20 if verifier else 21)
 opt=t.optim.AdamW(net.parameters(),lr=0.004,weight_decay=0.02)
 for epoch in range(32):
  if epoch==24: opt.param_groups[0]['lr']=0.001
  for ii in t.randperm(len(x)).split(128):
   z=net(x[ii]*8.)
   if verifier:
    # Twenty independent conditional approval logits share a query projection.
    # Train all named candidates against the same question, with no positive
    # candidate on unsupported prompts. Emphasize confusing negatives.
    target=(y[ii,None]==t.arange(20)).float()
    weights=1+target*12+(1-target)*5*z.detach().sigmoid()
    loss=(F.binary_cross_entropy_with_logits(z,target,reduction='none')*weights).mean()
   else:
    loss=F.cross_entropy(z,y[ii])
   opt.zero_grad(set_to_none=True)
   loss.backward()
   opt.step()
 return net.eval()
def save_model(net,name):
 arrays=[p.detach().numpy() for p in net.parameters()]
 with open(name+'.bin','wb') as f:
  for a in arrays: f.write(a.astype('<f4').tobytes())
def calibrate(score, approval, pred):
 # Asymmetric development objective: gain 1 for a correct call, lose 8 for an
 # incorrect call. A skipped call scores zero. Prefer fewer calls on ties.
 def metrics(accepted):
  right=int((accepted&(pred==yd)).sum())
  wrong=int((accepted&(pred!=yd)).sum())
  denied=int((accepted&(yd==20)).sum())
  return dict(right=right,wrong=wrong,denied=denied,skip=len(yd)-right-wrong)
 def select(with_review):
  options=[]
  for cut in [.45,.60,.75,.85,.90,.95,.975,.99,1.01]:
   for threshold in ([.5,.7,.85,.95,.99] if with_review else [0.]):
    accepted=(pred!=20)&(score>=cut)&(approval>=threshold)
    a=metrics(accepted)
    options.append(((a['right']-8*a['wrong'],-a['wrong'],-cut,-threshold),dict(cut=cut,approval=threshold,**a)))
  return max(options,key=lambda z:z[0])[1]
 return dict(proposer=select(False),review=select(True),raw=metrics(pred!=20))
for seed in [226,473]:
 t0=time.monotonic()
 folder=pathlib.Path('seed'+str(seed))
 folder.mkdir(exist_ok=False)
 proposer=fit(seed,False)
 verifier=fit(seed,True)
 with t.no_grad():
  probs=proposer(xd*8.).softmax(1)
  score,pred=probs.max(1)
  v=verifier(xd*8.).sigmoid()
  check=v[t.arange(len(yd)),pred.clamp(max=19)]
  m=calibrate(score,check,pred)
  assert t.isfinite(probs).all() and t.isfinite(v).all()
  save_model(proposer,str(folder/'proposer'))
  save_model(verifier,str(folder/'reviewer'))
  m.update(seed=seed,train=len(y),dev=len(yd),seconds=time.monotonic()-t0)
  (folder/'policy.json').write_text(json.dumps(m,indent=2)+'\n')
  np.column_stack([probs.numpy(),v.numpy()]).astype('<f4').tofile(folder/'parity.f32')
  print(json.dumps(m),flush=True)
