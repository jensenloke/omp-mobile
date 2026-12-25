from pathlib import Path
import numpy as np,json,csv,collections
from scipy.special import softmax
p=Path('cancel')
def read(n):return json.loads((p/(n+'.json')).read_text())
D=read('test');rows=read('scores');speed=read('speed')
assert len(rows)==len(D)==1280 and [d['q'] for d in D]==read('inputs') and len(set(read('inputs')))==1280
assert max(d['near'] for d in D)<.85
assert len(read('train'))==9968 and len({x['q'] for x in read('train')})==9968
for k in ['revised','revised2']:
 r=read(k+'/run');assert r['epochs']==3 and r['device']=='NVIDIA GB10' and min(r['deltas'])>0
F=json.load(open('candidate/fields.json'))
keys=list(rows[0]['decisions'])
spec={'approved':('cross',-1),'previous':('cross',0),'previous2':('cross2',0),'gateOnly':('cross',1),'tunedOnly':('revised',0),'tunedOnly2':('revised2',0),'updated':('revised',1),'updated2':('revised2',1),'checkAll':('revised',-1),'checkAll2':('revised2',-1),'always':('cross',-1)}
names=list(rows[0]['raw'])
for k in names:
 P=softmax(np.array([r['roles'][k] for r in rows]).reshape(-1,8,4),axis=2)[:,:,0]
 for probs,r in zip(P,rows):
  j=int(probs.argmax());pick=('battery.' if j<5 else 'storage.')+F[j] if probs[j]>=.8 and (probs>=.2).sum()==1 else 'pass'
  assert r['raw'][k]==pick
for r in rows:
 z=r['decisions'];a=z['rank']
 assert z['veto']==('pass' if r['flags'][0] else a)
 for k,(model,g) in spec.items():
  x=r['raw'][model]
  v=x if x.split('.')[0]==a.split('.')[0] else 'pass'
  assert z[k]==(v if g<0 or r['flags'][g] else a)
assert min(speed['temperatures'])>0 and max(speed['temperatures'])<40
assert len(speed['times'])==6 and all(len(t)==320 for t in speed['times'].values())
kind=np.array([d['kind'] for d in D]);frame=np.array([d['frame'] for d in D])
E=np.array([d['label']+'.'+d['field'] if d['field'] else 'pass' for d in D])
G=collections.defaultdict(dict)
for i,d in enumerate(D):G[d['set']][d['kind']]=i
triples=np.array([[a[t] for t in ['keep','switch','cancel']] for a in G.values() if 'switch' in a])
pairs=np.array([[a[t] for t in ['restore','withdraw']] for a in G.values() if 'restore' in a])
assert triples.shape==(256,3) and pairs.shape==(96,2)
for a,b,c in triples:
 assert D[a]['first']==D[a]['field']!=D[b]['field']==D[b]['second'] and E[c]=='pass'
 for key in ['first','second']:assert D[a][key]==D[b][key]==D[c][key]
slices={k:kind==k for k in ['keep','switch','cancel','restore','withdraw','clean','typo','guard']}
slices.update(cancelled=np.isin(kind,['cancel','withdraw']),changed=np.isin(kind,['switch','restore']),ordinary=np.isin(kind,['clean','typo']),all=np.ones(len(D),bool))
outs={k:np.array([r['decisions'][k] for r in rows]) for k in keys}
outs.update({'raw_'+k:np.array([r['raw'][k] for r in rows]) for k in names})
stats={};m={}
for k,out in outs.items():
 hit=(out==E)&(E!='pass');wrong=(out!='pass')&(E!='pass')&(out!=E);bad=(out!='pass')&(E=='pass')
 tri=(out[triples]==E[triples]).all(1);pair=(out[pairs]==E[pairs]).all(1)
 called=np.zeros(len(rows),bool)
 if k in spec:
  mod,g=spec[k];called=np.array([k=='always' or (r['decisions']['rank']!='pass' and (g<0 or r['flags'][g])) for r in rows])
 data=m[k]=dict(triples=int(tri.sum()),pairs=int(pair.sum()))
 for label,sel in slices.items():
  data[label]=dict(n=int(sel.sum()),correct=int(hit[sel].sum()),wrong=int(wrong[sel].sum()),unwanted=int(bad[sel].sum()),checks=int(called[sel].sum()) if not k.startswith('raw_') else None)
 if k in speed['times']:
  t=speed['times'][k];data['ms']=np.percentile(t,[50,95,99]).tolist();data['mean']=float(np.mean(t))
 stats[k]=dict(cancelled=bad,changed=hit,ordinary=hit,keep=hit)
 print(k,*[data[z]['unwanted'] for z in ['cancel','withdraw']],*[data[z]['correct'] for z in ['switch','restore','keep','ordinary']],data['all']['wrong'],data['guard']['unwanted'],data['triples'],data['all']['checks'],[round(x,2) for x in data.get('ms',[])])
rng=np.random.default_rng(1782)
intervals={}
for k,b in [('updated','previous'),('updated2','previous2'),('tunedOnly','previous'),('tunedOnly2','previous2'),('updated','gateOnly'),('updated','rank'),('checkAll','approved'),('raw_revised','raw_cross'),('raw_revised2','raw_cross2')]:
 result=intervals[k+'-'+b]={}
 for label in stats[k]:
  mask=slices[label];diff=stats[k][label].astype(int)-stats[b][label].astype(int)
  samples=np.zeros(10000)
  for part in np.unique(kind[mask]):
   sub=kind==part
   totals=[diff[sub&(frame==g)].sum() for g in np.unique(frame[sub])]
   samples+=rng.choice(totals,size=(10000,len(totals))).sum(1)
  result[label]=[float(100*diff[mask].mean()),*np.percentile(100*samples/mask.sum(),[2.5,97.5]).tolist()]
for name,obj in [('summary',m),('intervals',intervals)]: (p/(name+'.json')).write_text(json.dumps(obj,indent=2))
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['set','kind','question','expected','oldFlag','newFlag',*outs])
 for i in sorted(range(len(D)),key=lambda j:(D[j]['set'],D[j]['slot'])):w.writerow([D[i]['set'],kind[i],D[i]['q'],E[i],*rows[i]['flags'],*[v[i] for v in outs.values()]])
