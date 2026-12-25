from pathlib import Path
import numpy as np,json
from scipy.special import softmax,expit
from scipy.optimize import minimize_scalar
from sklearn.linear_model import LogisticRegression
p=Path('selective')
def read(n):return json.loads((p/(n+'.json')).read_text())
cal,val=read('cal'),read('val')
labels=read('initial')['labels']
def logits(x,path):
 w=np.fromfile(path,dtype='<f4');h=128;d=26
 return np.tanh(x@w[:384*h].reshape(384,h)+w[384*h:385*h])@w[385*h:-d].reshape(h,d)+w[-d:]
def parts(z):
 a,b,c,d,e,f,g=np.split(np.asarray(z,dtype=float),np.cumsum(list(map(len,labels)))[:-1],axis=1)
 ix=b[:,[0,2]].argmax(1)*2
 tool=np.array(labels[1])[ix]
 legal=np.array([[s in (['free','used','total'] if k=='storage' else ['percentage','plugged','health','temperature','status']) for s in labels[2]] for k in tool])
 iy=np.where(legal,c,-1e9).argmax(1)
 field=np.array(labels[2])[iy]
 def margin(mat,idx):
  idx=np.broadcast_to(idx,len(mat));mask=np.arange(mat.shape[1])==idx[:,None]
  return np.where(mask,mat,-np.inf).max(1)-np.where(mask,-np.inf,mat).max(1)
 features=np.stack([margin(m,i) for m,i in zip((a,b,c,d,e,f,g),(0,ix,iy,1,1,1,1))],1)
 allow=np.min(features[:,:6],1)>0
 legacy=np.min([softmax(m,1).max(1) for m in [a,b,c,d,e,f]],axis=0)>=.6
 return tool,field,features,allow,legacy
def scores(z,rows,cfg=None,kind='raw'):
 tool,field,x,gate,legacy=parts(z)
 neg=np.array([r['label']=='pass' for r in rows])
 ok=np.array([r['label']==k and (not r.get('field') or r['field']==f) for r,k,f in zip(rows,tool,field)])
 y=~neg
 if cfg is None:
  cfg={'kind':kind}
  if kind=='temp':
   def loss(T):return np.logaddexp(0,np.where(y,-1.,1.)*x[:,-1]/T).mean()
   cfg['T']=float(minimize_scalar(loss,bounds=(.1,50),method='bounded').x)
  if kind=='stack':
   lr=LogisticRegression(C=.2,max_iter=1000).fit(x,y)
   cfg.update(coef=lr.coef_[0].tolist(),bias=float(lr.intercept_[0]))
 raw=x[:,-1]
 score=x@cfg['coef']+cfg['bias'] if cfg['kind']=='stack' else raw/cfg.get('T',1.)
 return dict(tool=tool,field=field,ok=ok,neg=neg,score=score,gate=gate&legacy,prob=expit(score),cfg=cfg,raw=raw,features=x)
def rank(a):return np.argsort(-a['score'],kind='stable')
def stats(a,cut):
 use=a['gate']&(a['score']>=cut);ok=a['ok'];neg=a['neg']
 return [int((use&ok).sum()),int((use&neg).sum()),int((use&~neg&~ok).sum())]
def threshold(a,budget):
 ix=rank(a);ix=ix[a['gate'][ix]]
 bad=(~a['ok']&~a['neg'])[ix].cumsum()
 viol=np.flatnonzero((a['neg'][ix].cumsum()>budget)|(bad>0))
 return float(a['score'][ix[viol[0]]]+1e-7) if len(viol) else -1000.
def metrics(a):
 y=~a['neg'];prob=a['prob'];ece=0.;bins=[]
 for j in range(10):
  mask=np.minimum((prob*10).astype(int),9)==j
  if mask.any():
   pred=float(prob[mask].mean());obs=float(y[mask].mean());ece+=mask.mean()*abs(pred-obs);bins.append([int(mask.sum()),pred,obs])
 ix=rank(a);risks=(~a['ok'][ix]).cumsum()/np.arange(1,len(ix)+1)
 return dict(brier=float(np.mean((prob-y)**2)),ece=float(ece),aurc=float(risks.mean()),bins=bins)
legacycut=float(np.log(.994/.006))
def fit(z,budget):
 out={}
 for kind in ['raw','temp','stack']:
  a=scores(z[:len(cal)],cal,kind=kind);b=scores(z[len(cal):],val,a['cfg'])
  cut=threshold(a,budget)
  out[kind]=dict(cfg=a['cfg'],cut=cut,cal=stats(a,cut),val=stats(b,cut),**metrics(b))
 return out
def baseline():
 files={'prior':('base','abstain/net.bin'),'contrast':('tuned','contrast/net.bin'),'fixed':('base','contrast/control.bin')}
 return {k:logits(np.fromfile(p/(f+'.bin'),dtype='<f4').reshape(-1,384),path) for k,(f,path) in files.items()}
if __name__=='__main__':
 n=len(read('audit'));models=baseline();old=read('audit')
 for k,z in models.items():
  a=scores(z[:n],old);use=a['gate']&(a['score']>=legacycut);bad=use&a['neg']
  print(k,'audit',stats(a,legacycut),'first1271',int(bad[:1271].sum()),'FP logits',np.round(np.quantile(a['score'][bad],[0,.5,1]),2))
  np.save(p/(k+'-logits.npy'),z)
  models[k]=z[n:]
 budget=stats(scores(models['prior'][:len(cal)],cal),legacycut)[1]
 print('budget',budget,'val previous',stats(scores(models['prior'][len(cal):],val),legacycut))
 for f in sorted(p.glob('*/logits.npy')):models[f.parent.name]=np.load(f)
 out={}
 for k,z in models.items():
  m=fit(z,budget);out[k]=m
  print(k,'raw',m['raw']['val'],'stack',m['stack']['val'],'brier',*[round(x['brier'],3) for x in m.values()],'aurc',round(m['stack']['aurc'],3))
 (p/'experiments.json').write_text(json.dumps(out))
