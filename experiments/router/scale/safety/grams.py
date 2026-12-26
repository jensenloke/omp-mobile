"""Complementary learned sequencing cue. No question rules or entity dictionaries."""
import json,pathlib,platform
import numpy as np
import torch
from torch import nn
torch.set_num_threads(2)
torch.set_num_interop_threads(1)
torch.manual_seed(914)
D=32768
def signal(q):
    buf=b' '+q.lower().encode('utf-8')+b' '
    feats=set()
    for i in range(len(buf)):
        k=1
        for j,c in enumerate(buf[i:i+5]):
            k=(k*257+c)&(D-1)
            if j>=1: feats.add(k)
    return sorted(feats)
def data(name):
    r=json.load(open(name+'.json'))
    arr=[signal(a['q']) for a in r]
    return torch.tensor([a['target']!='skip' for a in r],dtype=torch.float),r, nn.utils.rnn.pad_sequence([torch.tensor(v,dtype=torch.long) for v in arr],batch_first=True,padding_value=D)
y,_,x=data('train')
yd,dev,xd=data('dev')
g=nn.EmbeddingBag(D+1,1,mode='sum',padding_idx=D)
nn.init.zeros_(g.weight)
opt=torch.optim.AdamW(g.parameters(),lr=.015,weight_decay=.03)
for epoch in range(15):
    for i in torch.randperm(len(y)).split(128):
        loss=nn.functional.binary_cross_entropy_with_logits(g(x[i]).flatten(),y[i])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
g.eval()
g.weight.detach().numpy().astype('<f4').tofile('grams.bin')
score=g(xd).flatten().sigmoid().detach().numpy()
score.astype('<f4').tofile('gramparity.f32')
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
report=dict(seed=914,arch=platform.machine(),torch=str(torch.__version__),baseline=baseline,curves=curves,chosen=chosen)
print(report,flush=True)
pathlib.Path('grams.json').write_text(json.dumps(report,indent=2)+'\n')
