"""Cross-check the aggregate interpretation against private profiles and raw HTTP records."""
from pathlib import Path
from collections import Counter
from statistics import median
import json
P=Path('scale')
def load(k):return json.loads((P/(k+'.json')).read_text())
data=load('scored')
p=load('profiles')
req=[json.loads(s) for s in (P/'live-requests.jsonl').read_text().splitlines()]
assert len(data)==len(p)==len(req)==364
full=[a for a in data if a['style']=='full']
assert len(full)==350
calls=[];native=[];examples=Counter();miss=Counter()
for x in full:
 j=x['j'];traces=req[j]['traces'];profile=p[str(j)]
 assert req[j]['j']==j and len(traces)==len(profile['calls'])==len(x['calls'])
 for c,t in zip(profile['calls'],traces):
  assert c['link']=='complete' and c['http']==t['status']
  assert c['logged_messages']==len(t['body']['messages'])
  assert c['prefix_reused']==0
  calls.append(c)
  if x['mode']=='original' and x['attempted']:
   fn=t['reply']['choices'][0]['message']['tool_calls'][0]['function']
   assert fn['name']=='read_'+x['id']
   assert json.loads(fn['arguments'])==({} if x['arg'] is None else {'arg':x['arg']})
   native.append(c)
  if x['mode']=='hierarchy' and x['size']>2:
   assert x['stage']=='decision' and not x.get('group')
   miss[c['finish']]+=1
  if x['mode']=='shortlist' and x['size']==20 and x['positive']:
   positive=any(m['role']=='assistant' and m['content']!='skip' for m in t['body']['messages'])
   examples[str(positive)+'_n']+=1
   examples[str(positive)+'_right']+=int(x['complete'])
assert len(calls)==241
a={r['i']:r for r in full if r['size']==20 and r['mode']=='flat'}
b={r['i']:r for r in full if r['size']==20 and r['mode']=='hybrid'}
matched={}
for direct in (True,False):
 ids=[i for i in a if a[i]['complete'] and b[i]['complete'] and (not b[i]['calls'])==direct]
 if not direct:
  for i in ids:assert req[a[i]['j']]['traces'][0]['body']==req[b[i]['j']]['traces'][0]['body']
 matched['direct' if direct else 'fallback']=dict(n=len(ids),flat_ms=round(median(a[i]['ms'] for i in ids),2),
    hybrid_ms=round(median(b[i]['ms'] for i in ids),2),hybrid_faster=sum(b[i]['ms']<a[i]['ms'] for i in ids),
    paired_saving_ms=round(median(a[i]['ms']-b[i]['ms'] for i in ids),2))
report=dict(main_calls=len(calls),raw_native_success=dict(Counter(c['raw_kind'] for c in native)),
  http=dict(Counter(c['http'] for c in calls)),hierarchy_first_step_failures=miss,shortlist_examples=examples,
  matched_20=matched,positive_loads=sum(c['load_ms']>0 for c in calls),
  attempt_seconds=round(sum(r['ms'] for r in full)/1000,3),
  main_span_seconds=round((full[-1]['start']+full[-1]['ms']-full[0]['start'])/1000,3),
  seconds={f:round(sum(c[f] for c in calls)/1000,3) for f in ('ms','load_ms','prefill_ms','decode_ms')})
(P/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
