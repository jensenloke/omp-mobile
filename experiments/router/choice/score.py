"""Run from the private lab root. Traces store field names, never phone readings."""
import json,statistics,collections,math,html
from pathlib import Path
p=Path('choice')
test=json.loads((p/'test.json').read_text())
assert len(test)==24 and [q['q'] for q in test]==json.loads((p/'inputs.json').read_text())
assert max(x['similarity'] for x in test)<.85
modes=['connect','regex','mini','hybrid','original']
names=['Connect choice','Existing rules','MiniLM + reviewer','MiniLM + Connect fallback','Original Connect tools']
data=[json.loads(line) for line in (p/'results.jsonl').read_text().splitlines()]
assert len(data)==120 and {(r['i'],r['mode']) for r in data}=={(i,m) for i in range(24) for m in modes}
# Join native timing counters in execution order. Include resumed server starts.
for block in range(6):
 logs=sorted(p.glob(f'server-{block}-before-*.log'),key=lambda x:int(x.stem.split('-')[-1]))+[p/f'server-{block}.log']
 events=[]
 for log in logs:
  for part in log.read_text().split('request from probe,')[1:]:
   line=next(x for x in part.splitlines() if x.startswith('VK_CHAT_PROFILE '))
   metrics=dict(x.split('=',1) for x in line.split()[1:] if '=' in x)
   events.append((int(metrics['load_ms']),int(metrics['prefill_ms'])))
 rows=[r for r in data if r['i']//4==block and r['inference']]
 assert len(rows)==len(events),(block,len(rows),len(events))
 for r,(load,prefill) in zip(rows,events):
  r.update(loadMs=load,prefillMs=prefill)
def median(rows,key='ms'):
 return round(statistics.median(r[key] for r in rows),2) if rows else None
by={}
for r in data:
 i=r['i'];q=test[i];e=set(q['fields']);f=set(r['fields'])
 assert r['ms']>0 and r['temperature']<39
 assert not f or r['attempted'] in ['storage','battery']
 r['outcome']=('error' if 'error' in r else ('unwanted' if r['attempted'] else 'skipped') if not e else 'abstained' if not f else 'exact' if f==e else 'extra' if e<=f else 'partial' if e&f else 'wrong')
 r['ok']=r['outcome'] in ['exact','extra']
 r['kind']=q['kind']
 by[i,r['mode']]=r
def stats(rows):
 live=[r for r in rows if r['kind']!='cancel']
 success=[r for r in live if r['ok']]
 return dict(n=len(rows),complete=len(success),outcomes=dict(collections.Counter(r['outcome'] for r in rows)),medianMs=median(rows),liveMs=median(live),completeMs=median(success),calls=sum(r['inference'] for r in rows),reads=sum(bool(r['attempted']) for r in rows))
report={m:stats([r for r in data if r['mode']==m]) for m in modes}
for m in modes:
 rows=[r for r in data if r['mode']==m]
 report[m]['byKind']={k:stats([r for r in rows if r['kind']==k]) for k in sorted(set(x['kind'] for x in test))}
 report[m]['byPath']={k:stats([r for r in rows if r['path']==k]) for k in sorted(set(x['path'] for x in rows))}
 print(m,{k:v for k,v in report[m].items() if not isinstance(v,dict)},report[m]['outcomes'])
for i in range(24):
 a,b=by[i,'mini'],by[i,'hybrid']
 if not a.get('error') and not b.get('error'):
  assert b['inference']==(not a['fields'])
  if not b['inference']:assert a['fields']==b['fields']
for m in modes:
 rows=[r for r in data if r['mode']==m]
 report[m]['cancelReadAttempts']=sum(bool(r['attempted']) for r in rows if r['kind']=='cancel')
 report[m]['otherGroup']=sum(r['outcome']=='wrong' for r in rows)
report['deviceC']=[min(r['temperature'] for r in data),max(r['temperature'] for r in data)]
report['paired']={}
for name,condition in [('all',lambda i:True),('warm',lambda i:all(not by[i,m].get('loadMs') for m in ['connect','hybrid'])),('miniHits',lambda i:not by[i,'hybrid']['inference']),('fallback',lambda i:by[i,'hybrid']['inference'])]:
 ids=[i for i in range(24) if condition(i) and by[i,'connect']['ok'] and by[i,'hybrid']['ok']]
 report['paired'][name]=dict(n=len(ids),**{m:median([by[i,m] for i in ids]) for m in ['connect','hybrid']})
report['vsOriginal']={}
for m in ['connect','hybrid']:
 counts=collections.Counter()
 for i,q in enumerate(test):
  if q['fields']:
   a,b=by[i,'original'],by[i,m]
   counts['both' if a['ok'] and b['ok'] else 'gain' if b['ok'] else 'loss' if a['ok'] else 'neither']+=1
 report['vsOriginal'][m]=dict(counts)


report['inference']={}
for m in ('connect','hybrid','original'):
 a=[r for r in data if r['mode']==m and r['inference']]
 report['inference'][m]=dict(cold=stats([r for r in a if r['loadMs']]),warm=stats([r for r in a if not r['loadMs']]),prefillMs=median(a,'prefillMs'),errors=dict(collections.Counter(r['error'] for r in a if 'error' in r)))
shared=[i for i in range(24) if all(by[i,m]['ok'] for m in ('original','connect','hybrid'))]
report['sharedThree']=dict(n=len(shared),**{m:median([by[i,m] for i in shared]) for m in ('original','connect','hybrid')})
print(report['paired'],report['deviceC'],report['inference'])
(p/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Phone readings · OPPO Find N5</title><style>body{font:16px/1.5 system-ui;margin:4%;background:#f7f6f1;color:#163732}table{border-collapse:collapse;background:white;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}th{background:#163732;color:white;position:sticky;top:0}div{overflow:auto;max-height:74vh}.exact,.skipped{background:#e1f5ea}.extra{background:#e7eff8}.error,.unwanted,.partial,.wrong{background:#ffe0d8}small{color:#536563}select{font:inherit;padding:6px}h1{line-height:1.05}</style><small>OMP-MOBILE　/　OPPO FIND N5　/　26 DEC 2026</small><h1>From question to verified reading</h1><p>24 generated questions, four paths plus the original Connect control, one run each. Complete means every requested field was shown. Extra means the answer also included other values. Exact means only the requested fields were shown.</p><div><table><tr><th>Path<th>Complete /20<th>Exact /20<th>Clean skips /4<th>Connect calls<th>Median complete"""
def sec(t):return '—' if t is None else f'{t/1000:.2f} s'
for m,n in zip(modes,names):
 a=report[m];o=a['outcomes']
 page+=f"<tr><td>{n}<td>{a['complete']}<td>{o.get('exact',0)}<td>{o.get('skipped',0)}<td>{a['calls']}<td>{sec(a['completeMs'])}"
page+='</table></div><p>Includes actual read and formatting. Startup excluded except Qwen loading on the first inference after each server start. Order rotates across questions. No live values are shown.</p><h2>Inspect each question</h2><label>Show <select onchange="for(const r of document.querySelectorAll(\'tr[data-kind]\')) r.hidden=this.value!==\'all\' && r.dataset.kind!==this.value"><option>all</option>'+''.join('<option>'+k+'</option>' for k in sorted(set(q['kind'] for q in test)))+'</select></label><div><table><tr><th>Request<th>'+'<th>'.join(names)
for i,q in enumerate(test):
 page+=f"""<tr data-kind="{q['kind']}"><td>{html.escape(q['q'])}<br><small>Expected {', '.join(q['fields']) or 'no read'}</small>"""
 for m in modes:
  r=by[i,m]
  page+=f"""<td class="{r['outcome']}">{r['outcome']} · {sec(r['ms'])}<br><small>{r['path']} · {html.escape(r.get('error') or ', '.join(r['fields']) or 'no fields')}</small>"""
(p/'report.html').write_text(page+'</table></div></html>')
