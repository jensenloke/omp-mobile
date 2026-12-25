from pathlib import Path
import numpy as np,json,csv,collections
from scipy.special import softmax
p=Path('suffice')
def read(n):return json.loads((p/(n+'.json')).read_text())
D=read('test');rows=read('scores');speed=read('speed')
assert len(rows)==len(D)==1696 and [d['q'] for d in D]==read('inputs') and len(set(read('inputs')))==1696
assert max(d['near'] for d in D)<.85
assert len(read('train'))==20620 and len({x['q'] for x in read('train')})==20620
for k in ['scope','scope2']:
 r=read(k+'/run');assert r['epochs']==3 and r['device']=='NVIDIA GB10' and min(r['deltas'])>0
F=json.load(open('candidate/fields.json'))
import sys
sys.path.insert(0,'selective')
from metrics import scores

keys=list(rows[0]['d'])
cfg=json.load(open('rank/locked.json'))['ranker']
base={}
for name in ['intent','scope','scope2']:
 a=scores([r['scores'][name] for r in rows],D,cfg)
 base[name]=[t+'.'+f if ok else 'pass' for t,f,ok in zip(a['tool'],a['field'],a['gate']&(a['score']>=cfg['cut']))]
cuts=json.load(open('revision/cuts.json'))
spec=read('methods')
assert set(spec)==set(keys)
assert not any(read('frozen/run')['deltas'])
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
   p0,p1,p2=softmax(r['heads']['scope' if g=='reviewOnly' else g]['z'])
   act='direct' if p0>=.9 else 'defer' if p2>=.8 and g!='reviewOnly' else 'review'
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
assert min(speed['temperatures'])>0 and max(speed['temperatures'])<40
assert len(speed['times'])==6 and all(len(t)==320 for t in speed['times'].values())
kind=np.array([d['kind'] for d in D]);frame=np.array([d['frame'] for d in D])
E=np.array([d['label']+'.'+d['field'] if d['field'] else 'pass' for d in D])
G=collections.defaultdict(dict)
for i,d in enumerate(D):G[d['set']][d['kind']]=i
groups=np.array([[a[t] for t in ['both','reject','mention']] for a in G.values() if 'both' in a])
assert groups.shape==(288,3) and len(G)==288+64+128+64+64+64

for a,b,c in groups:
 assert D[a]['probe']==D[b]['field']==D[c]['field'] and E[a]=='pass'

slices={k:kind==k for k in sorted(set(kind))}
slices.update(partial=np.isin(kind,['both','extra']),single=np.isin(kind,['reject','mention']),ordinary=np.isin(kind,['clean','typo']),cancelled=np.isin(kind,['cancel','withdraw']),all=np.ones(len(D),bool))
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
 a=summary[k]=dict(triples=int(good.sum()))
 for label,sub in slices.items():
  sel=sub&valid
  a[label]=dict(n=int(sel.sum()),correct=int(right[sel].sum()),wrong=int(wrong[sel].sum()),unwanted=int(bad[sel].sum()),checks=int(called[sel].sum()),uncheckedBad=int((bad&sel&~called).sum()))
  a[label].update({z:int((acts[sel]==z).sum()) for z in ['direct','defer','blocked']})
  a[label]['checkedRight']=int((right&called&sel).sum())
  a[label]['directWrong']=int((wrong&~called&sel).sum())
 stats[k]=dict(bypass=bad&~called,both=bad,extra=bad,single=right,ordinary=right,switch=right,cancelled=bad,triples=good)
 print(k,'both extra single triples switch cancel ordinary wrong guard',a['both']['unwanted'],a['extra']['unwanted'],a['single']['correct'],a['triples'],a['switch']['correct'],a['cancelled']['unwanted'],a['ordinary']['correct'],a['all']['wrong'],a['guard']['unwanted'])
rng=np.random.default_rng(1782);intervals={}
for k,b in [('updated','previous'),('updated2','previous'),('frozen','previous'),('checkAll','priorAll'),('updated','proposer'),('updated','reviewOnly')]:
 result=intervals[k+'-'+b]={}
 for name in stats[k]:

  diff=stats[k][name].astype(int)-stats[b][name].astype(int)
  sel=slices['both' if name in ['triples','bypass'] else name]
  if name=='triples':frames=frame[groups[:,0]]
  else:frames=frame[sel];diff=diff[sel]
  totals=[diff[frames==g].sum() for g in np.unique(frames)]
  boot=rng.choice(totals,size=(10000,len(totals))).sum(1)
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
