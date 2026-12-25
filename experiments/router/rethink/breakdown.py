"""Describe where correct switches are retained or lost. Never adjust the decision rule."""
import json,collections,numpy as np
from pathlib import Path
from scipy.special import softmax
p=Path('rethink')
def read(n):return json.loads((p/(n+'.json')).read_text())
D,R=read('test'),read('scores')
F=json.load(open('candidate/fields.json'))
out={}
for key,verifier in [('previous','revised'),('updated','resolve'),('updated2','resolve2')]:
 counts=collections.defaultdict(collections.Counter)
 for d,r in zip(D,R):
  if d['kind']!='switch':continue
  gold=d['label']+'.'+d['field']
  before=r['d']['stage'];after=r['d'][key]
  prob=softmax(np.array(r['roles'][verifier]).reshape(8,4),axis=1)[:,0]
  assert (before=='pass')<= (after=='pass')
  for group in ['all',d['type'],'frame'+str(d['frame'])]:
   c=counts[group];c['n']+=1
   c['correct']+=int(after==gold);c['wrong']+=int(after not in ['pass',gold])
   c['blockedUpstream']+=int(before=='pass')
   c['correctBefore']+=int(before==gold)
   c['kept']+=int(before==after==gold)
   c['rescued']+=int(before!=gold and after==gold)
   if before==gold and after=='pass':
    assert r['checked'][key]
    if prob.max()<.8:c['belowThreshold']+=1
    elif (prob>=.2).sum()>1:c['competing']+=1
    else:c['toolConflict']+=1
   if before==gold and after not in [gold,'pass']:c['overruled']+=1
   c['rawTopCorrect']+=int(F[prob.argmax()]==d['field'])
   c['rawConfidentCorrect']+=int(F[prob.argmax()]==d['field'] and prob.max()>=.8 and (prob>=.2).sum()==1)
 out[key]=counts
 print(key,counts['all'])
for k in ['updated','updated2']:
 diffs=[out[k]['frame'+str(i)]['correct']-out['previous']['frame'+str(i)]['correct'] for i in range(16)]
 print(k,'switch gains by wording',diffs,'leave-one-frame range',sum(diffs)-max(diffs),sum(diffs)-min(diffs))
(p/'breakdown.json').write_text(json.dumps(out,indent=2))
