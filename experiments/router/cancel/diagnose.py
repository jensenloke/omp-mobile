import json,collections
from pathlib import Path
p=Path('cancel')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');R=read('scores');out={}
for k,model,g in [('previous','cross',0),('updated','revised',1),('updated2','revised2',1)]:
 a=collections.defaultdict(collections.Counter)
 for d,r in zip(D,R):
  key=d['kind'];b=r['decisions']['rank'];v=r['decisions'][k]
  expect=d['label']+'.'+d['field'] if d['field'] else 'pass'
  for label in [key,'style_'+d['type']]:
   z=a[label];z['n']+=1
   if expect=='pass':
    if b=='pass':z['blockedFirst']+=1
    elif v=='pass':z['stoppedByVerifier']+=1
    elif r['flags'][g]:z['unwantedAfterCheck']+=1
    else:z['unwantedUnchecked']+=1
   else:
    if b=='pass':z['blockedFirst']+=1
    elif v=='pass':z['blockedSecond']+=1
    elif v==expect:z['correct']+=1
    else:z['wrong']+=1
    if r['raw'][model]==expect:z['verifierAloneCorrect']+=1
    if b==expect and v=='pass':z['lostCorrect']+=1
    if b!=expect and v==expect:z['repaired']+=1
 out[k]={key:dict(z) for key,z in a.items()}
 for name in ['cancel','withdraw','restore','switch','keep']:print(k,name,dict(a[name]))
(p/'diagnostics.json').write_text(json.dumps(out,indent=2))
