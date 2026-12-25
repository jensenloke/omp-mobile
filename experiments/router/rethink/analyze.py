from pathlib import Path
import numpy as np,json,csv,collections
from scipy.special import softmax
p=Path('rethink')
def read(n):return json.loads((p/(n+'.json')).read_text())
D=read('test');rows=read('scores');speed=read('speed')
assert len(rows)==len(D)==1408 and [d['q'] for d in D]==read('inputs') and len(set(read('inputs')))==1408
assert max(d['near'] for d in D)<.85
assert len(read('train'))==15160 and len({x['q'] for x in read('train')})==15160
for k in ['resolve','resolve2']:
 r=read(k+'/run');assert r['epochs']==3 and r['device']=='NVIDIA GB10' and min(r['deltas'])>0
F=json.load(open('candidate/fields.json'))
import sys
sys.path.insert(0,'selective')
from metrics import scores

keys=list(rows[0]['d'])
cfg=json.load(open('rank/locked.json'))['ranker']
base={}
for name in ['ranker','intent']:
 a=scores([r['scores'][name] for r in rows],D,cfg)
 base[name]=[t+'.'+f if ok else 'pass' for t,f,ok in zip(a['tool'],a['field'],a['gate']&(a['score']>=cfg['cut']))]
cuts=json.load(open('revision/cuts.json'))
spec=read('methods')
assert set(spec)==set(keys)
P={k:softmax(np.array([r['roles'][k] for r in rows]).reshape(-1,8,4),axis=2)[:,:,0] for k in ['revised','resolve','resolve2']}
for i,r in enumerate(rows):
 flags=r['flags']=dict(old=r['old'],early=r['early'],on=True,off=False)
 for k,h in r['heads'].items():
  x,y,z=h['z'];val=np.logaddexp(y,z)-x
  assert abs(val-h['score'])<1e-7 and h['label']==np.argmax(h['z'])
  flags[k]=bool(val>cuts[k])
 for k,(model,g,verifier,*agree) in spec.items():
  probs=P[verifier][i]
  j=int(probs.argmax());pick=('battery.' if j<5 else 'storage.')+F[j] if probs[j]>=.8 and (probs>=.2).sum()==1 else 'pass'
  a=base[model][i];use=a!='pass' and flags[g]
  v=pick if pick.split('.')[0]==a.split('.')[0] else 'pass'
  if agree and a!=v:v="pass"
  assert r['checked'][k]==use and r['d'][k]==(v if use else a),(i,k)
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
slices={k:kind==k for k in ['keep','switch','cancel','restore','withdraw','clean','typo','guard','steady']}
slices.update(cancelled=np.isin(kind,['cancel','withdraw']),changed=np.isin(kind,['switch','restore']),ordinary=np.isin(kind,['clean','typo']),all=np.ones(len(D),bool))
outs={k:np.array([r['d'][k] for r in rows]) for k in keys}
stats={};m={}
for k,out in outs.items():
 hit=(out==E)&(E!='pass');wrong=(out!='pass')&(E!='pass')&(out!=E);bad=(out!='pass')&(E=='pass')
 tri=(out[triples]==E[triples]).all(1);pair=(out[pairs]==E[pairs]).all(1)
 called=np.array([r['checked'][k] for r in rows])
 data=m[k]=dict(triples=int(tri.sum()),pairs=int(pair.sum()))
 for label,sel in slices.items():
  data[label]=dict(n=int(sel.sum()),correct=int(hit[sel].sum()),wrong=int(wrong[sel].sum()),unwanted=int(bad[sel].sum()),checks=int(called[sel].sum()) if not k.startswith('raw_') else None)
 if k in speed['times']:
  t=speed['times'][k];data['ms']=np.percentile(t,[50,95,99]).tolist();data['mean']=float(np.mean(t))
 stats[k]=dict(cancelled=bad,changed=hit,ordinary=hit,keep=hit,steady=hit,switch=hit,restore=hit,wrongSwitch=wrong,wrongAll=wrong)
 print(k,*[data[z]['unwanted'] for z in ['cancel','withdraw']],*[data[z]['correct'] for z in ['switch','restore','keep','ordinary']],data['all']['wrong'],data['guard']['unwanted'],data['triples'],data['all']['checks'],[round(x,2) for x in data.get('ms',[])])
rng=np.random.default_rng(1782)
intervals={}
for k,b in [('updated','previous'),('updated2','previous'),('updated','stage'),('updated2','stage'),('agree','previous'),('checkAll','priorAll'),('olderNew','older')]:
 result=intervals[k+'-'+b]={}
 for label in stats[k]:
  mask=slices[{"wrongSwitch":"switch","wrongAll":"all"}.get(label,label)];diff=stats[k][label].astype(int)-stats[b][label].astype(int)
  samples=np.zeros(10000)
  for part in np.unique(kind[mask]):
   sub=kind==part
   totals=[diff[sub&(frame==g)].sum() for g in np.unique(frame[sub])]
   samples+=rng.choice(totals,size=(10000,len(totals))).sum(1)
  result[label]=[float(100*diff[mask].mean()),*np.percentile(100*samples/mask.sum(),[2.5,97.5]).tolist()]
for name,obj in [('summary',m),('intervals',intervals)]: (p/(name+'.json')).write_text(json.dumps(obj,indent=2))
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['set','kind','question','expected','oldFlag','newFlag','revisionClass',*outs])
 for i in sorted(range(len(D)),key=lambda j:(D[j]['set'],D[j]['slot'])):w.writerow([D[i]['set'],kind[i],D[i]['q'],E[i],rows[i]['old'],rows[i]['flags']['intent'],rows[i]['heads']['intent']['label'],*[v[i] for v in outs.values()]])
diag={}
for k in ['previous','updated','updated2','agree','agree2','checkAll','priorAll']:
 d=diag[k]={}
 for subset in ['switch','keep','restore','cancelled','steady','ordinary']:
  counts=collections.Counter()
  for i in np.flatnonzero(slices[subset]):
   def code(a):return 'pass' if a=='pass' else 'correct' if a==E[i] else 'wrong'
   counts[code(outs['stage'][i])+'_to_'+code(outs[k][i])]+=1
   if outs[k][i]!='pass':counts['checkedProposal' if rows[i]['checked'][k] else 'uncheckedProposal']+=1
  d[subset]=dict(counts)
 assert all(r['checked'][k]==r['checked']['previous'] for r in rows) or k in ['checkAll','priorAll']
(p/'diagnostics.json').write_text(json.dumps(diag,indent=2))
