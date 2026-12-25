from metrics import *
import csv
D=read('blind');L=read('locked');idx=np.argsort(read('order'));N=len(D)
assert [read('testInputs')[i] for i in idx]==[r['q'] for r in D]
assert N==896 and all(x['group']==i//16 and (x['label']=='pass')==bool(i%2) for i,x in enumerate(D))
M={};data={};vectors={};live=read('live')
def rates(ok,neg,use):
 return np.stack([ok&use,neg&use,~ok&~neg&use],1).astype(int)
def add(k,v,t):
 vectors[k]=v
 M[k]=dict(counts=v.sum(0).tolist(),lat=np.percentile(t,[50,95,99]).tolist(),pairs=int(((v[::2,0]==1)&(v[1::2,1]==0)).sum()))
 print(k,M[k]['counts'],np.round(M[k]['lat'],2))
def assess(k):
 o=read(k+'-test');r=[o['rows'][i] for i in idx];m=o['meta'];cfg=L[k]
 a=scores([x[2:] for x in r],D,cfg);use=a['gate']&(a['score']>=cfg['cut'])
 assert all(x[0]==t and (t=='pass' or x[1]==f) for x,t,f in zip(r,np.where(use,a['tool'],'pass'),a['field']))
 add(k,rates(a['ok'],a['neg'],use),m['lat'])
 data[k]=[[s,bool(g),t,f,bool(b)] for s,g,t,f,b in zip(a['score'],a['gate'],a['tool'],a['field'],a['ok'])]
 ix=rank(a);ix=ix[a['gate'][ix]];bad=np.flatnonzero(a['neg'][ix].cumsum()>M['prior']['counts'][1])
 cut=float(np.nextafter(a['score'][ix[bad[0]]],np.inf)) if len(bad) else -1000
 M[k].update(**metrics(a),match=stats(a,cut),matchCut=cut,init=m['init'],cold=m['cold'],peak=m['peakKiB']/1024,live=float(np.median([x['total'] for x in live if x['k']==k])),kinds={s:vectors[k][[x['kind']==s for x in D]].sum(0).tolist() for s in sorted(set(x['kind'] for x in D))})
for k in L:assess(k)
for j in range(5):
 if not (p/f'older{j}.json').exists():continue
 rows=read(f'older{j}')
 for k in rows[0]:
  r=[rows[i][k] for i in idx]
  add(k,rates(np.array([t==d['label'] and (not f or f==d['field']) for (t,f,_),d in zip(r,D)]),np.array([x['label']=='pass' for x in D]),np.array([x[0]!='pass' for x in r])),[x[2] for x in r])
rng=np.random.default_rng(42);w=rng.multinomial(56,[1/56]*56,size=10000)
for k,v in vectors.items():
 b=(v-vectors['prior']).reshape(56,16,3).sum(1)
 M[k]['diff']=(b.sum(0)*100/448).tolist()
 M[k]['ci']=np.percentile(w@b*100/448,[2.5,97.5],axis=0).T.tolist()
 if k in L:
  print(k,M[k]['match'],np.round(M[k]['ci'][:2],2).tolist(),M[k]['pairs'])
for k in ['prior','div12']:print(k,M[k]['kinds'])
F=read('free');supp={}
for k,cfg in L.items():
 if (p/(k+'-free.json')).exists():
  a=scores([x[2:] for x in read(k+'-free')['rows']],F,cfg)
  supp[k]=stats(a,cfg['cut'])
print('supp',supp)
with open(p/'decisions.csv','w') as f:
 wr=csv.writer(f);wr.writerow(['question','expected','field','family','type',*M])
 for i,d in enumerate(D):
  wr.writerow([d[x] for x in ['q','label','field','group','kind']]+[next((s for s,b in zip(['hit','false','wrong'],v[i]) if b),'defer') for v in vectors.values()])
(p/'results.json').write_text(json.dumps(dict(models=M,supp=supp),indent=2))
(p/'points.json').write_text(json.dumps(data))
