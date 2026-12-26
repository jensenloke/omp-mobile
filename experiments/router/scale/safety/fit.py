"""Fit an independent answerability veto using only the frozen training split."""
import json, pathlib, platform
import numpy as np
import torch
from torch import nn
torch.set_num_threads(2)
torch.set_num_interop_threads(1)
torch.manual_seed(119)
def data(split):
    r=json.load(open(split+'.json'))
    x=np.fromfile(split+'.f32','<f4').reshape(len(r),384)
    return torch.from_numpy(x)*8.,torch.tensor([a['target']!='skip' for a in r],dtype=torch.float),r
x,y,_=data('train')
xd,yd,dev=data('dev')
g=nn.Sequential(nn.Linear(384,64),nn.Tanh(),nn.Dropout(.15),nn.Linear(64,1))
opt=torch.optim.AdamW(g.parameters(),lr=.003,weight_decay=.02)
for epoch in range(24):
    if epoch==18: opt.param_groups[0]['lr']=.0008
    for i in torch.randperm(len(y)).split(128):
        loss=nn.functional.binary_cross_entropy_with_logits(g(x[i]).flatten(),y[i])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
g.eval()
with open('gate.bin','wb') as f:
    for p in g.parameters(): f.write(p.detach().numpy().astype('<f4').tobytes())
score=g(xd).flatten().sigmoid().detach().numpy()
score.astype('<f4').tofile('parity.f32')
names=json.load(open('labels.json'))
p=np.fromfile('seed226/parity.f32','<f4').reshape(len(dev),41)
idx=p[:,:21].argmax(1)
rows=np.arange(len(dev))
conf=p[rows,idx]
check=p[rows,21+np.minimum(19,idx)]
target=np.array([names.index(r['target']) for r in dev])
def metrics(accepted):
    good=(idx==target)&accepted
    wrong=(idx!=target)&accepted
    return dict(right=int(good.sum()),wrong=int(wrong.sum()),negative=int((wrong&(target==20)).sum()))
base=(idx!=20)&(conf>=.99)&(check>=.99)
baseline=metrics(base)
assert baseline==dict(right=99,wrong=5,negative=4)
# No extra calls are enabled. Choose a veto with at least 75 correct development calls left.
curves=[dict(threshold=t,**metrics(base&(score>=t))) for t in [0,.25,.5,.65,.75,.85,.9,.95,.975,.99,.995,.999]]
chosen=min([r for r in curves if r['right']>=75],key=lambda r:(r['wrong'],r['negative'],-r['right'],r['threshold']))
report=dict(seed=119,arch=platform.machine(),torch=str(torch.__version__),baseline=baseline,curves=curves,chosen=chosen)
print(report,flush=True)
pathlib.Path('veto.json').write_text(json.dumps(report,indent=2)+'\n')
