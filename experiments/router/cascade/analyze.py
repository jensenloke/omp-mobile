from pathlib import Path
import json,collections,csv
import numpy as np
p=Path('cascade')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');R=read('result');rows=R['rows'];n=len(D)
assert n==len(rows)==1696 and [x['q'] for x in D]==read('inputs') and len(set(read('inputs')))==n
assert max(x['near'] for x in D)<.85
kinds=np.array([x['kind'] for x in D]);frame=np.array([x['frame'] for x in D])
expected=np.array([x['label']+'.'+x['field'] if x['field'] else 'pass' for x in D])
group=collections.defaultdict(dict)
for i,d in enumerate(D):
 if d['set']<500:group[d['set']][d['slot']]=i
trials=np.array([[x[j],x[j+2],x[j+4]] for x in group.values() for j in range(2)])
assert trials.shape==(384,3)
for i,j,h in trials:
 assert expected[i]!=expected[j] and expected[h]=='pass'
 assert D[i]['q'][slice(*D[i]['mark'])]==D[j]['q'][slice(*D[j]['rival'])]
 assert D[i]['q'][slice(*D[i]['rival'])]==D[j]['q'][slice(*D[j]['mark'])]
for r in rows:
 base=r['rank'][0];sel=r['selective'];checked=sel[2]
 assert r['always'][2] and r['approved'][2]==(base!='pass') and r['always'][0]==r['approved'][0]
 assert sel[0]==(r['always'][0] if checked else base)
 assert r['veto'][0]==('pass' if checked else base)
 assert all(v[0]=='pass' or v[0].split('.')[0]==base.split('.')[0] for v in r.values())
cut=read('gate')['cut']
assert all(r['selective'][2]==(r['rank'][0]!='pass' and r['selective'][3]>cut) for r in rows)
assert min(R['temperatures'])>0 and max(R['temperatures'])<40
simple=np.isin(kinds,['clean','typo']);comp=kinds=='flip';neg=kinds=='neither';guard=np.isin(kinds,['defer','deferTypo'])
slices=dict(simple=simple,competing=comp,neither=neg,guard=guard,free=kinds=='free',all=np.ones(n,bool))
keys=['rank','always','approved','selective','veto']
summary={};stats={};choices={}
for k in keys:
 out=choices[k]=np.array([r[k][0] for r in rows]);lat=np.array([r[k][1] for r in rows]);calls=np.array([r[k][2] for r in rows])
 hit=(out==expected)&(out!='pass');wrong=(out!='pass')&(expected!='pass')&(out!=expected);false=(out!='pass')&(expected=='pass')
 complete=(expected[trials]==out[trials]).all(1)
 v=summary[k]=dict(trials=int(complete.sum()))
 for t,mask in slices.items():
  v[t]=dict(n=int(mask.sum()),correct=int(hit[mask].sum()),wrong=int(wrong[mask].sum()),unwanted=int(false[mask].sum()),calls=int(calls[mask].sum()),median=float(np.median(lat[mask])),p95=float(np.percentile(lat[mask],95)),mean=float(lat[mask].mean()))
 stats[k]=dict(simple=hit[simple],competing=hit[comp],wrong=wrong[comp],unwanted=false[neg],trials=complete)
 print(k,v['trials'],v['all'],[(x,v[x]['correct'],v[x]['wrong'],v[x]['unwanted'],v[x]['calls']) for x in ['simple','competing','neither','guard','free']])
rng=np.random.default_rng(8221)
def boot(diff,f):
 b=np.array([diff[f==v].mean() for v in np.unique(f)])
 samples=rng.choice(b,size=(10000,len(b))).mean(1)
 return [float(diff.mean()*100),*np.percentile(100*samples,[2.5,97.5]).tolist()]
intervals={}
for k,b in [('selective','rank'),('selective','approved'),('selective','veto'),('approved','rank')]:
 intervals[k+'-'+b]={z:boot(stats[k][z].astype(float)-stats[b][z],idx) for z,idx in dict(simple=frame[simple],competing=frame[comp],wrong=frame[comp],unwanted=frame[neg],trials=frame[trials[:,0]]).items()}
for name,data in [('summary',summary),('intervals',intervals)]: (p/(name+'.json')).write_text(json.dumps(data,indent=2))
with open(p/'decisions.csv','w') as f:
 w=csv.writer(f);w.writerow(['set','kind','question','expected','verified by selective',*keys])
 for i,d in enumerate(D):w.writerow([d['set'],d['kind'],d['q'],expected[i],rows[i]['selective'][2],*[choices[k][i] for k in keys]])
