import numpy as np,json,collections,csv
from pathlib import Path
from scipy.special import softmax
p=Path('candidate')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');F=read('fields');K=['cross','jointrole','cross2','jointrole2']
ix=[i for i,d in enumerate(D) if 'roles' in d]
assert len(ix)==1152
Y=np.array([['RXMA'.index(x) for x in D[i]['roles']] for i in ix])
frame=np.array([D[i]['frame'] for i in ix])
assert (np.sum(Y!=3,1)==2).all()
def matrix(y,z):return np.bincount((4*y+z).ravel(),minlength=16).reshape(4,4)
def f1(m):
 t=np.diagonal(m,axis1=-2,axis2=-1)
 return 2*t/np.maximum(m.sum(-2)+m.sum(-1),1)
rng=np.random.default_rng(2501)
w=rng.multinomial(24,[1/24]*24,size=10000)
boot={};summary={};codes={};probs={}
for k in K:
 if not (p/(k+'.json')).exists():continue
 r=read(k);P=softmax(np.array(r['roles']).reshape(-1,8,4),axis=2)
 assert len(P)==len(D) and np.isfinite(P).all()
 Z=P[ix].argmax(2);mask=Y!=3
 codes[k]=[''.join('RXMA'[a] for a in row) for row in P.argmax(2)]
 probs[k]=P
 m=matrix(Y[mask],Z[mask]);f=f1(m)[:3];full=matrix(Y,Z)
 arr=np.stack([matrix(Y[(frame==g)[:,None]&mask],Z[(frame==g)[:,None]&mask]) for g in range(24)])
 boot[k]=f1(np.einsum('ij,jkl->ikl',w,arr))[:,:3].mean(1)
 out=summary[k]=dict(named=m.tolist(),all=full.tolist(),macro=float(f.mean()),byRole=f.tolist(),exactNamed=int(((Y==Z)|~mask).all(1).sum()),exactEight=int((Y==Z).all(1).sum()),absent=int(full[3,3]),absentN=int(full[3].sum()),roleMs=np.percentile(r['roleMs'],[50,95]).tolist())
 print(k,round(out['macro'],4),out['exactNamed'],out['exactEight'],out['byRole'],out['roleMs'],m.tolist())
for a,b in [('cross','jointrole'),('cross2','jointrole2')]:
 if a in boot and b in boot:
  summary[a]['difference']=[summary[a]['macro']-summary[b]['macro'],*np.percentile(boot[a]-boot[b],[2.5,97.5]).tolist()]
  print(a,summary[a]['difference'])
(p/'roleSummary.json').write_text(json.dumps(summary,indent=2))
(p/'codes.json').write_text(json.dumps(codes))
with (p/'roles.csv').open('w') as file:
 wr=csv.writer(file);wr.writerow(['question','field','expected',*codes])
 for i in ix:
  for j,f in enumerate(F):wr.writerow([D[i]['q'],f,D[i]['roles'][j],*[codes[k][i][j] for k in codes]])
