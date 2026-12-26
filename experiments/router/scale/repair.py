"""Pre-registered decision-only A/B, independent of the end-to-end results."""
from pathlib import Path
from statistics import median
from math import comb
import hashlib, json,random,sys
from collections import Counter
from telemetry import profiles,records,summary
p=Path('scale')
def read(k):return json.loads((p/(k+'.json')).read_text())
def digest(k):return hashlib.sha256((p/k).read_bytes()).hexdigest()
def base(split):
 if split=='dev':
  dev=read('model/dev')
  return [dict(q=dev[i]['q'],id=dev[i]['target'],arg=None) for i in (17,50,87,20,6,34,4,25)]
 assert split=='confirm' and read('dev-score')['advance']
 return read('blind/reserve')
def prepare(split):
 rows=base(split)
 jobs=[]
 for i,r in enumerate(rows):
  for style in ('control','demonstrated'):
   jobs.append(dict(i=i,q=r['q'],denied=False,mode='shortlist',size=20,style=style))
 random.Random(33512).shuffle(jobs)
 name=split+'-jobs.json'
 (p/name).write_text(json.dumps(jobs,ensure_ascii=False))
 (p/(split+'-jobs.sha256')).write_text(digest(name)+'  scale/'+name+'\n')
 print(split,len(jobs),'jobs',digest(name))
def score(split):
 rows=base(split)
 jobs=read(split+'-jobs')
 res=[json.loads(s) for s in (p/(split+'-results.jsonl')).read_text().splitlines()]
 assert len(res)==len(jobs)==2*len(rows)
 issues=Counter()
 requests=records('requests',issues,split)
 prof,_=profiles(records('results',issues,split),requests,issues)
 assert not any(issues.values()),issues
 assert len(prof)==len(res)
 seen={}
 for j,a in enumerate(res):
  assert j==a['j'] and len(prof[j]['calls'])==1 and prof[j]['calls'][0]['link']=='complete'
  payload=requests[j][0]['traces'][0]['body']
  assert payload['temperature']==0 and payload['max_tokens']==16
  messages=payload['messages']
  assert messages[-1]['content']==jobs[j]['q']
  if a['style']=='demonstrated':
   assert [m['content'] for m in messages if m['role']=='assistant']==a['top']+['skip']
  spec=[a['top'],messages[0],messages[-1]]
  assert seen.setdefault(a['i'],spec)==spec
 stats={};correct={}
 for style in ('control','demonstrated'):
  r=[a for a in res if a['style']==style]
  assert sorted(x['i'] for x in r)==list(range(len(rows)))
  good=set();wrong=0;clean=0;errors=0;hit=0;neg=0;onneg=0
  for a in r:
   i=a['i'];gold=rows[i];j=jobs[a['j']]
   assert j['i']==i and j['style']==style and j['q']==gold['q'] and not a['attempted']
   errors+=int(bool(a.get('error')))
   if gold['id']=='skip':
    neg+=1;onneg+=int(a['stage']=='proposed')
    if a['stage']=='abstain' and not a.get('error'):clean+=1;good.add(i)
   else:
    hit+=int(gold['id'] in a['top'])
    arg=gold['arg']
    if arg in ('1','2','3'):arg=int(arg)
    if a['stage']=='proposed':
     if a['id']==gold['id'] and a['arg']==arg:good.add(i)
     else:wrong+=1
  calls=[prof[a['j']]['calls'][0] for a in r]
  correct[style]=good
  stats[style]=dict(n=len(rows),positive=len(rows)-neg,correct=len(good)-clean,top3=hit,wrong=wrong,
     negative=neg,false_approval=onneg,clean=clean,errors=errors,median_ms=round(median(x['ms'] for x in r),2),
     measured_calls=len(calls),tokens=summary(c['prefill_tokens'] for c in calls),
     prefill_ms=summary(c['prefill_ms'] for c in calls),cold=sum(c['load_ms']>0 for c in calls),
     outcomes=dict(Counter(a['stage'] for a in r)))
 a,b=stats.values()
 win=len(correct['demonstrated']-correct['control']);loss=len(correct['control']-correct['demonstrated'])
 n=win+loss
 stats.update(wins=win,losses=loss,p=round(min(1.,sum(comb(n,i) for i in range(min(win,loss)+1))*2/(2**n)),5))
 if split=='dev':stats['advance']=win>=loss and b['false_approval']<=a['false_approval'] and b['errors']<=a['errors'] and b['wrong']<=a['wrong']
 (p/(split+'-score.json')).write_text(json.dumps(stats,indent=2)+'\n')
 print(stats)
if __name__=='__main__':
 assert sys.argv[2] in ('dev','confirm')
 {'prepare':prepare,'score':score}[sys.argv[1]](sys.argv[2])
