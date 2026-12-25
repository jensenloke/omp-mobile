from pathlib import Path
import json,csv,sys
import numpy as np
sys.path.insert(0,'selective')
from metrics import scores
p=Path('transfer')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('test');L=get('locked');n=len(D)
assert get('inputs')==[d['q'] for d in D] and len(set(get('inputs')))==n
out={};M={};dec={}
groups=sorted(set(d['group'] for d in D if d['group']>=0))
kinds=['clean','edited','multi','target','time','advice','statement','deny','scope','condition','free']
mask=np.array([x['group']>=0 for x in D])
neg=np.array([x['label']=='pass' for x in D])
def counts(v,t):return v[t].sum(0).tolist()
def add(k,r,t):
 assert len(r)==n==len(t)
 route=np.array([x[0] for x in r]);assert set(route)<=set(['pass','battery','storage','other'])
 use=route!='pass';ok=np.array([d['label']==a and (not f or d['field']==f) for d,(a,f,*_) in zip(D,r)])
 v=out[k]=np.stack([use&ok,use&neg,use&~neg&~ok],1).astype(int)
 dec[k]=[a if a=='pass' or not f else a+'.'+f for a,f,*_ in r]
 m=M[k]=dict(main=counts(v,mask),free=counts(v,~mask),lat=np.percentile(t,[50,95,99]).tolist(),by={s:counts(v,np.array([x['kind']==s for x in D])) for s in kinds})
 pairs={}
 for d,row in zip(D,v):
  if d['group']>=0:pairs.setdefault(d['pair'],[]).append(int(row[0]+row[1]))
 m['complete']=sum(sum(z)==2 and len(z)==3 and all(v[i,1]==0 for i in pairidx[key]) for key,z in pairs.items())
 print(k,m['main'],m['free'],m['by']['clean'][0],m['by']['edited'][0],m['complete'],np.round(m['lat'],2))
pairidx={}
for i,d in enumerate(D):
 if mask[i]:pairidx.setdefault(d['pair'],[]).append(i)
assert all(len(ix)==3 and neg[ix].sum()==1 for ix in pairidx.values())
for k,c in L.items():
 r=get(k);rows=r['rows'];a=scores([x[2:] for x in rows],D,c)
 pred=np.where(a['gate']&(a['score']>=c['cut']),a['tool'],'pass')
 assert all(x[0]==t and (t=='pass' or x[1]==f) for x,t,f in zip(rows,pred,a['field']))
 add(k,rows,r['meta']['lat'])
for j in range(5):
 r=get('older'+str(j))
 for k in r[0]:add(k,[x[k] for x in r],[x[k][2] for x in r])
assert len(M)==25
rng=np.random.default_rng(725);w=rng.multinomial(len(groups),[1/len(groups)]*len(groups),size=10000)
ixs=[np.array([i for i,d in enumerate(D) if d['group']==g]) for g in groups]
den=np.array([[len(ix)-neg[ix].sum(),neg[ix].sum(),len(ix)-neg[ix].sum()] for ix in ixs])
for k,v in out.items():
 M[k]['vs']={}
 for b in ['div4','cost4','repeat']:
  z=np.array([(v[ix]-out[b][ix]).sum(0) for ix in ixs])
  M[k]['vs'][b]=dict(delta=(100*z.sum(0)/den.sum(0)).tolist(),ci=np.percentile(100*(w@z)/(w@den),[1.25,98.75],axis=0).T.tolist())
print('primary',M['expanded']['vs'])
(p/'summary.json').write_text(json.dumps(M,indent=2))
(p/'choices.json').write_text(json.dumps(dec))
with (p/'decisions.csv').open('w') as f:
 wr=csv.writer(f);wr.writerow(['pair','style','question','expected',*M])
 for i in sorted(range(n),key=lambda i:(D[i]['pair'],kinds.index(D[i]['kind']))):
  x=D[i];wr.writerow([x['pair'],x['kind'],x['q'],x['field'] or 'pass',*[dec[k][i] for k in M]])
