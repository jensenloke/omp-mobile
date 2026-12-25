from data import p,read
import numpy as np,json
train,cal=[read(p/(f+'.json')) for f in ('train','cal')]
X=np.fromfile(p/'features.bin',dtype='<f4').reshape(-1,384)
n=len(train);assert len(X)==n+len(cal)
tasks=['act','tool','field','target','time','steps','decision'];labels=[sorted({r[k] for r in train if r[k] is not None}) for k in tasks]
Y=np.hstack([np.array([[float(c==r[k]) for c in ls] for r in train+cal],dtype='f') for k,ls in zip(tasks,labels)])
rng=np.random.default_rng(921)
h=128
w=[rng.normal(0,.09,(384,h)).astype('f'),np.zeros(h,'f'),rng.normal(0,.1,(h,Y.shape[1])).astype('f'),np.zeros(Y.shape[1],'f')]
mom=[np.zeros_like(a) for a in w];var=[np.zeros_like(a) for a in w]
cuts=np.cumsum(list(map(len,labels)))[:-1]
mask=np.hstack([np.repeat(y.sum(1,keepdims=True),y.shape[1],axis=1)*weight for y,weight in zip(np.split(Y,cuts,axis=1),[1,1,1,1,1,1,1.5])])
def pred(x):
 z=np.tanh(x@w[0]+w[1]); logits=z@w[2]+w[3]
 ps=[]
 for l in np.split(logits,cuts,axis=1):
  a=np.exp(l-l.max(1,keepdims=True));ps.append(a/a.sum(1,keepdims=True))
 return z,ps
step=0
for epoch in range(32):
 for ix in np.array_split(rng.permutation(n),32):
  step+=1;x=X[ix];z,ps=pred(x);g=(np.hstack(ps)-Y[ix])*mask[ix]/len(ix)
  dz=(g@w[2].T)*(1-z*z)
  grads=[x.T@dz,dz.sum(0),z.T@g,g.sum(0)]
  for j,grad in enumerate(grads):
   mom[j]=.9*mom[j]+.1*grad;var[j]=.999*var[j]+.001*grad*grad
   w[j]-=.006*(mom[j]/(1-.9**step)/(np.sqrt(var[j]/(1-.999**step))+1e-8)+.003*w[j])
_,ps=pred(X[n:])
def evaluate(t):
 good=bad=0
 for i,row in enumerate(cal):
  a,k,f,target,time,steps,action=[ls[pr[i].argmax()] for ls,pr in zip(labels,ps)]
  if a!='ask' or k=='pass' or f=='none' or (target,time,steps)!=("phone","now","single") or min(pr[i].max() for pr in ps[:-1])<.60 or ps[-1][i,1]<t:continue
  if row['label']==k and row['field']==f:good+=1
  else:bad+=1
 return bad,-good
t=min([i/1000 for i in range(900,1000)],key=lambda v:(*evaluate(v),v))
print(labels,t,evaluate(t),evaluate(.9))
np.concatenate([a.ravel() for a in w]).astype('<f4').tofile(p/'net.bin')
(p/'net.json').write_text(json.dumps(dict(tasks=tasks,labels=labels,h=h,threshold=t)))
(p/'expected.json').write_text(json.dumps(np.hstack(ps).tolist()))
