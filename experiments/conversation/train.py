"""Fit four independent multinomial heads on numeric inputs. No phone data."""
import numpy as np, scipy, scipy.sparse as sp
from scipy.optimize import minimize
import json,os,time,hashlib,platform
from pathlib import Path
def report(**values):print(json.dumps(values,sort_keys=True),flush=True)
info=json.loads(Path("labels.json").read_bytes())
D=info['d']
y=info['y'];N=len(y)
x=np.fromfile('emb.f32',dtype='<f4').reshape(N,384).astype('float64')
s=sp.csr_matrix((np.fromfile('values.bin',dtype='<f4'),np.fromfile('columns.bin',dtype='<i4'),np.fromfile('rowptr.bin',dtype='<i4')),shape=(N,D),dtype='float64')
s.sort_indices()
assert np.isfinite(s.data).all() and np.isfinite(x).all()
assert np.allclose(np.linalg.norm(x,axis=1),1.,atol=.001)
report(arch=platform.machine(),machine=platform.node() if os.getenv('REPORT_NODE') else 'DGX Spark',python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,n=N,d=D)
def fit(idx,alpha,beta,l2):
    keep=np.array([row[idx]!=None for row in y])
    labels=sorted(set(row[idx] for row in y if row[idx]))
    Y=np.array([labels.index(row[idx]) for row in y if row[idx]])
    m=len(Y);k=len(labels)
    weights=(m/(k*np.bincount(Y)))**.45
    weights=weights[Y];weights*=m/weights.sum()
    A=x[keep]*alpha if alpha else None
    B=s[keep]*beta if beta else None
    a=384 if alpha else 0
    d=a+(D if beta else 0)
    reg=np.full((d+1,1),l2);reg[-1]=.001*.15**2
    slots=np.arange(m)
    def objective(w):
        w=w.reshape(d+1,k)
        scores=np.tile(w[-1]*.15,(m,1))
        if alpha:scores+=A@w[:a]
        if beta:scores+=B@w[a:d]
        scores-=scores.max(1,keepdims=True)
        p=np.exp(scores)
        p/=p.sum(1,keepdims=True)
        loss=-np.log(p[slots,Y]).dot(weights)
        p[slots,Y]-=1;p*=weights[:,None]
        grad=w*reg
        loss+=.5*np.sum(w*grad)
        if alpha:grad[:a]+=A.T@p
        if beta:grad[a:d]+=B.T@p
        grad[-1]+=p.sum(0)*.15
        return loss,grad.ravel()
    start=time.monotonic()
    result=minimize(objective,np.zeros((d+1)*k),jac=True,method='L-BFGS-B',options=dict(maxiter=760,maxcor=6,ftol=1e-8,gtol=3e-5))
    w=result.x.reshape(-1,k)
    assert np.isfinite(w).all() and result.fun>0
    report(head=info['names'][idx],variant=[alpha,beta,l2],n=m,loss=round(float(result.fun),5),converged=bool(result.success),iters=result.nit,seconds=round(time.monotonic()-start,2))
    # Fold the block scales into the coefficients. Shared scale per class
    # retains precision while keeping a portable byte-sized weights file.
    w[:a]*=alpha;w[a:d]*=beta
    scale=np.max(abs(w[:-1]),axis=0)/127
    values=np.rint(w[:-1]/scale).clip(-127,127).astype('int8')
    import base64
    return dict(labels=labels,bias=(w[-1]*.15).round(6).tolist(),scale=scale.round(8).tolist(),weights=base64.b64encode(values.tobytes()).decode('ascii'))
for name,alpha,beta in [('semantic',1,0),('sparse',0,1),('mixed',1,1.35)]:
    heads={h:fit(i,alpha,beta,.048) for i,h in enumerate(info['names'])}
    p=Path(name+'.json')
    p.write_text(json.dumps(dict(version=1,dense=bool(alpha),sparse=bool(beta),heads=heads),separators=(',',':')))
    report(model=name,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
