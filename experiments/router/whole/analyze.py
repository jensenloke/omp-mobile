from pathlib import Path
import numpy as np,json,csv,collections
from scipy.special import softmax
p=Path('whole')
def read(n):return json.loads((p/(n+'.json')).read_text())
D=read('test');rows=read('scores');speed=read('speed')
assert len(rows)==len(D)==1696 and [d['q'] for d in D]==read('inputs') and len(set(read('inputs')))==1696
assert max(d['near'] for d in D)<.85
assert len(read('train'))==18696 and len({x['q'] for x in read('train')})==18696
for k in ['full','full2']:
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
for i,r in enumerate(rows):
 flags=r['flags']=dict(old=r['old'],early=r['early'],on=True,off=False)
 for k,h in r['heads'].items():
  x,y,z=h['z'];val=np.logaddexp(y,z)-x
  assert abs(val-h['score'])<1e-7 and h['label']==np.argmax(h['z'])
  flags[k]=bool(val>cuts[k])
 assert bool(r['roles'])==(base['intent'][i]!='pass')
 for k,(model,g,verifier,*opts) in spec.items():
  a=base[model][i];use=a!='pass' and flags[g]
  v=a
  if use:
   raw=np.array(r['roles'][verifier])
   if len(opts)==2:
    assert len(raw)==(4 if verifier=='parent' else 2)
    if softmax(raw)[0]<opts[1]:v='pass'
   else:
    probs=softmax(raw.reshape(8,4),axis=1)[:,0]
    j=int(probs.argmax());pick=('battery.' if j<5 else 'storage.')+F[j] if probs[j]>=.8 and (probs>=.2).sum()==1 else 'pass'
    v=pick if pick.split('.')[0]==a.split('.')[0] else 'pass'
    if opts and opts[0] and a!=v:v='pass'
  assert r['checked'][k]==use and r['d'][k]==v,(i,k)
assert min(speed['temperatures'])>0 and max(speed['temperatures'])<40
assert len(speed['times'])==6 and all(len(t)==320 for t in speed['times'].values())
kind=np.array([d['kind'] for d in D]);frame=np.array([d['frame'] for d in D])
E=np.array([d['label']+'.'+d['field'] if d['field'] else 'pass' for d in D])
G=collections.defaultdict(dict)
for i,d in enumerate(D):G[d['set']][d['kind']]=i
groups=np.array([[a[t] for t in ['both','reject','mention']] for a in G.values() if 'both' in a])
assert groups.shape==(288,3) and len(G)==288+64+128+64+64+64
assert [x.get('probe') for x in D]==read('probes')
for a,b,c in groups:
 assert D[a]['probe']==D[b]['field']==D[c]['field'] and E[a]=='pass'
assert all(bool(r['probe'])==bool(d.get('probe')) for d,r in zip(D,rows))
slices={k:kind==k for k in sorted(set(kind))}
slices.update(partial=np.isin(kind,['both','extra']),single=np.isin(kind,['reject','mention']),ordinary=np.isin(kind,['clean','typo']),cancelled=np.isin(kind,['cancel','withdraw']),all=np.ones(len(D),bool))
for t in ['same','cross']:
 slices[t]=(kind=='both')&np.array([d['type']==t for d in D])
outs={k:np.array([r['d'][k] for r in rows]) for k in keys}
for k,v in [('previous','judge'),('updated','full'),('updated2','full2')]:
 outs['probe_'+k]=np.array([('battery.' if F.index(d['probe'])<5 else 'storage.')+d['probe'] if r['probe'] and softmax(r['probe'][v])[0]>=.8 else 'pass' for d,r in zip(D,rows)])
for k in ['previous','previous2','agree','updated','updated2','strict','strict2','oldStrict','priorAll','checkAll','checkAll2']:
 assert np.all((outs[k]=='pass')|(outs[k]==outs['stage']))
 assert all(r['checked'][k]==(r['d']['stage']!='pass' if k in ['priorAll','checkAll','checkAll2'] else r['checked']['previous']) for r in rows)
summary={};stats={}
for k,out in outs.items():
 probe=k.startswith('probe_')
 valid=np.array([bool(r['probe']) for r in rows]) if probe else slices['all']
 called=valid if probe else np.array([r['checked'][k] for r in rows])
 right=(out==E)&(E!='pass');wrong=(out!='pass')&(out!=E)&(E!='pass');bad=(out!='pass')&(E=='pass')
 good=(out[groups]==E[groups]).all(axis=1)
 a=summary[k]=dict(triples=int(good.sum()))
 for label,sub in slices.items():
  sel=sub&valid
  a[label]=dict(n=int(sel.sum()),correct=int(right[sel].sum()),wrong=int(wrong[sel].sum()),unwanted=int(bad[sel].sum()),checks=int(called[sel].sum()),uncheckedBad=int((bad&sel&~called).sum()))
 stats[k]=dict(both=bad,extra=bad,single=right,ordinary=right,switch=right,cancelled=bad,triples=good)
 print(k,'both extra single triples switch cancel ordinary wrong guard',a['both']['unwanted'],a['extra']['unwanted'],a['single']['correct'],a['triples'],a['switch']['correct'],a['cancelled']['unwanted'],a['ordinary']['correct'],a['all']['wrong'],a['guard']['unwanted'])
rng=np.random.default_rng(1782);intervals={}
for k,b in [('updated','previous'),('updated2','previous'),('checkAll','priorAll'),('checkAll','updated'),('strict','oldStrict'),('probe_updated','probe_previous'),('probe_updated2','probe_previous')]:
 result=intervals[k+'-'+b]={}
 for name in stats[k]:
  if k.startswith('probe') and name not in ['both','extra','single','triples']:continue
  diff=stats[k][name].astype(int)-stats[b][name].astype(int)
  sel=slices['both' if name=='triples' else name]
  if name=='triples':frames=frame[groups[:,0]]
  else:frames=frame[sel];diff=diff[sel]
  totals=[diff[frames==g].sum() for g in np.unique(frames)]
  boot=rng.choice(totals,size=(10000,len(totals))).sum(1)
  result[name]=[float(100*diff.mean()),*np.percentile(100*boot/len(diff),[2.5,97.5]).tolist()]
for name,obj in [('summary',summary),('intervals',intervals)]:(p/(name+'.json')).write_text(json.dumps(obj,indent=2))
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['set','kind','question','expected','review','candidate',*outs])
 for i in sorted(range(len(D)),key=lambda j:(D[j]['set'],D[j]['slot'])):
  w.writerow([D[i]['set'],kind[i],D[i]['q'],E[i],rows[i]['checked']['updated'],D[i].get('probe',''),*[v[i] if not k.startswith('probe') or rows[i]['probe'] else '' for k,v in outs.items()]])
