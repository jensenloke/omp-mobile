from pathlib import Path
import numpy as np,json,csv,collections
from scipy.special import softmax
import sys
root=Path('active')
local='--local' in sys.argv
p=root/'local' if local else root
def read(n):return json.loads(((p if n in ('scores','speed') else root)/(n+'.json')).read_text())
D=read('test');rows=read('scores');speed=read('speed')
assert len(rows)==len(D)==2112 and [d['q'] for d in D]==read('inputs') and len(set(read('inputs')))==2112
assert max(d['near'] for d in D)<.85
for n,size in [('a',24748),('b',22824)]:
 data=read(n+'/train');assert len(data)==size==len({d['q'] for d in data})
for k in ['a/lead','a/lead2','b/audit','b/audit2']:
 r=read(k+'/run');assert r['epochs']==3 and r['device']=='NVIDIA GB10' and min(r['deltas'])>0
F=json.load(open('candidate/fields.json'))
import sys
sys.path.insert(0,'selective')
from metrics import scores

keys=list(rows[0]['d'])
cfg=json.load(open('rank/locked.json'))['ranker']
base={}
for name in ['intent','scope','lead','lead2']:
 a=scores([r['scores'][name] for r in rows],D,cfg)
 base[name]=[t+'.'+f if ok else 'pass' for t,f,ok in zip(a['tool'],a['field'],a['gate']&(a['score']>=cfg['cut']))]
cuts=json.load(open('revision/cuts.json'))
spec=read('methods')
assert set(spec)==set(keys)
assert speed['local']==local
for i,r in enumerate(rows):
 for k,(model,g,*v) in spec.items():
  a=base[model][i];out=a
  if a=='pass':act='blocked'
  elif g=='off':act='direct'
  elif g=='all':act='review'
  elif g=='legacy':
   x,y,z=r['heads']['intent']['z']
   act='review' if np.logaddexp(y,z)-x>cuts['intent'] else 'direct'
  else:
   p0,p1,*tail=softmax(r['heads'][g]['z'])
   act='direct' if p0>=.9 else 'defer' if sum(tail)>=.8 else 'review'
  if act=='defer':out='pass'
  if act=='review':
   field=a.split('.')[1];ver=v[0] if v else 'full'
   raw=r['roles'][ver+'_'+field]
   if ver=='resolve':
    probs=softmax(np.array(raw).reshape(8,4),axis=1)[:,0]
    ok=probs[F.index(field)]>=.8 and (probs>=.2).sum()==1
   else:ok=softmax(raw)[0]>=.8
   if not ok:out='pass'
  assert act==r['actions'][k] and (act=='review')==r['checked'][k] and out==r['d'][k],(i,k)
if not local:assert min(speed['temperatures'])>0 and max(speed['temperatures'])<40
assert len(speed['times'])==6 and all(len(t)==320 for t in speed['times'].values())
kind=np.array([d['kind'] for d in D]);frame=np.array([d['frame'] for d in D])
E=np.array([d['label']+'.'+d['field'] if d['field'] else 'pass' for d in D])
G=collections.defaultdict(dict)
for i,d in enumerate(D):G[d['set']][d['kind']]=i
groups=np.array([[a[t] for t in ['both','reject','mention']] for a in G.values() if 'both' in a])
triples=np.array([[a[t] for t in ['keep','switch','cancel']] for a in G.values() if 'switch' in a])
pairs=np.array([[a[t] for t in ['restore','withdraw']] for a in G.values() if 'restore' in a])
assert groups.shape==(192,3) and triples.shape==(320,3) and pairs.shape==(128,2) and len(G)==192+64+320+128+64+64
for a,b,c in triples:
 assert D[a]['field']==D[a]['first']!=D[b]['field']==D[b]['second'] and E[c]=='pass'

for a,b,c in groups:
 assert D[a]['probe']==D[b]['field']==D[c]['field'] and E[a]=='pass'

slices={k:kind==k for k in sorted(set(kind))}
slices.update(changed=np.isin(kind,['switch','restore']),partial=np.isin(kind,['both','extra']),single=np.isin(kind,['reject','mention']),ordinary=np.isin(kind,['clean','typo']),cancelled=np.isin(kind,['cancel','withdraw']),all=np.ones(len(D),bool))
for t in ['same','cross']:
 slices[t]=(kind=='both')&np.array([d['type']==t for d in D])
outs={k:np.array([r['d'][k] for r in rows]) for k in keys}
summary={};stats={}
for k,out in outs.items():
 valid=slices['all']
 called=np.array([r['checked'][k] for r in rows])
 acts=np.array([r['actions'][k] for r in rows])
 right=(out==E)&(E!='pass');wrong=(out!='pass')&(out!=E)&(E!='pass');bad=(out!='pass')&(E=='pass')
 good=(out[groups]==E[groups]).all(axis=1)
 all3=(out[triples]==E[triples]).all(1);all2=(out[pairs]==E[pairs]).all(1)
 a=summary[k]=dict(triples=int(good.sum()),endings=int(all3.sum()),pairs=int(all2.sum()))
 for label,sub in slices.items():
  sel=sub&valid
  a[label]=dict(n=int(sel.sum()),correct=int(right[sel].sum()),wrong=int(wrong[sel].sum()),unwanted=int(bad[sel].sum()),checks=int(called[sel].sum()),uncheckedBad=int((bad&sel&~called).sum()))
  a[label].update({z:int((acts[sel]==z).sum()) for z in ['direct','defer','blocked']})
  a[label]['checkedRight']=int((right&called&sel).sum())
  a[label]['directWrong']=int((wrong&~called&sel).sum())
 stats[k]=dict(changed=right,restore=right,keep=right,endings=all3,pairs=all2,bypass=bad&~called,both=bad,extra=bad,single=right,ordinary=right,switch=right,cancelled=bad,triples=good)
 print(k,a['changed']['correct'],a['endings'],a['pairs'],'both extra single triples switch cancel ordinary wrong guard',a['both']['unwanted'],a['extra']['unwanted'],a['single']['correct'],a['triples'],a['switch']['correct'],a['cancelled']['unwanted'],a['ordinary']['correct'],a['all']['wrong'],a['guard']['unwanted'])
rng=np.random.default_rng(1782);intervals={}
for k,b in [('updated','previous'),('updated2','previous'),('firstOnly','previous'),('secondOnly','previous'),('updated','firstOnly'),('checkAll','priorAll'),('updated','proposer'),('updated','secondOnly')]:
 result=intervals[k+'-'+b]={}
 for name in stats[k]:

  diff=stats[k][name].astype(int)-stats[b][name].astype(int)
  if name in ('triples','endings','pairs'):
   ids={'triples':groups,'endings':triples,'pairs':pairs}[name][:,0]
  else:
   ids=np.flatnonzero(slices['both' if name=='bypass' else name]);diff=diff[ids]
  frames=frame[ids];parts=kind[ids]
  boot=np.zeros(10000)
  for part in np.unique(parts):
   totals=[diff[(frames==g)&(parts==part)].sum() for g in np.unique(frames[parts==part])]
   boot+=rng.choice(totals,size=(10000,len(totals))).sum(1)
  result[name]=[float(100*diff.mean()),*np.percentile(100*boot/len(diff),[2.5,97.5]).tolist()]
for name,obj in [('summary',summary),('intervals',intervals)]:(p/(name+'.json')).write_text(json.dumps(obj,indent=2))
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['set','kind','question','expected','oldPath','newPath',*outs])
 for i in sorted(range(len(D)),key=lambda j:(D[j]['set'],D[j]['slot'])):
  w.writerow([D[i]['set'],kind[i],D[i]['q'],E[i],rows[i]['actions']['previous'],rows[i]['actions']['updated'],*[v[i] for v in outs.values()]])
failure={}
for k in ('previous','updated','updated2'):
 errors=collections.Counter((int(frame[i]),rows[i]['actions'][k]) for i in np.flatnonzero(slices['cancelled']&(outs[k]!='pass')))
 failure[k]=[dict(frame=f,path=a,count=n) for (f,a),n in sorted(errors.items())]
 assert sum(errors.values())==summary[k]['cancelled']['unwanted']
(p/'cancellations.json').write_text(json.dumps(failure,indent=2))
