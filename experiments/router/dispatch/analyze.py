"""Replay the private phone ledger with the previous experiment's scoring contract."""
from pathlib import Path
import collections,hashlib,itertools,json,statistics,sys
from plan import modes
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scale'))
import telemetry as logs
import score as metric
p=metric.P=logs.BASE=Path('dispatch')
load=metric.load
lines=metric.lines
def write(name,data):
 (p/name).write_text(json.dumps(data,indent=1,ensure_ascii=False,allow_nan=False)+'\n')
def check(path,digest):assert hashlib.sha256((p/path).read_bytes()).hexdigest()==digest
def summary(rows):
 a=metric.summarize(rows)
 a['right_direct']=sum(r['complete'] and not r['calls'] for r in rows if r['mode'] not in ('rules','original','flat','shortlist','demonstrated','hierarchy'))
 a['direct']=sum(not r['calls'] and r['attempted'] for r in rows if r['mode'] not in ('rules','original','flat','shortlist','demonstrated','hierarchy'))
 a['direct_ms']=metric.latency([r for r in rows if r['complete'] and not r['calls']])
 a['fallback_ms']=metric.latency([r for r in rows if r['complete'] and r['calls'] and r['mode'] in ('hybrid','adaptive')])
 a['stopped']=sum(r.get('action')=='stop' for r in rows)
 a['missed_stop']=sum(r.get('action')=='stop' and r['positive'] for r in rows)
 a['referred']=sum(r.get('action')=='defer' for r in rows)
 a['call_ms']=metric.latency([r for r in rows if r['calls']])
 a['explicit_stop']=sum(r.get('action')=='stop' and r['clean'] for r in rows)
 a['cancel_n']=sum(r['kind']=='cancel' for r in rows)
 a['cancel_bad']=sum(r['kind']=='cancel' and r['attempted'] for r in rows)
 a['wrong_direct']=sum(r['bad'] and not r['calls'] for r in rows)
 a['wrong_after_qwen']=sum(r['bad'] and bool(r['calls']) for r in rows)
 a['handoff_correct']=sum(r['complete'] and bool(r['calls']) for r in rows)
 return a
def compare(rows,l,r):
 x={k['i']:k for k in rows if k['mode']==l};y={k['i']:k for k in rows if k['mode']==r}
 both=x.keys()&y.keys()
 report=metric.paired(list(x.values()),list(y.values()))
 matched=[i for i in both if x[i]['complete'] and y[i]['complete']]
 report.update(paired_valid_wins=sum(x[i]['valid'] and not y[i]['valid'] for i in both),
   paired_valid_losses=sum(not x[i]['valid'] and y[i]['valid'] for i in both),
   faster=sum(x[i]['ms']<y[i]['ms'] for i in matched),
   avoid=sum(not x[i]['calls'] and bool(y[i]['calls']) for i in both),
   extra_calls=sum(bool(x[i]['calls']) and not y[i]['calls'] for i in both))
 return report
def run(final):
 check('blind/live.json','1d4815a0d6664ff8b330b50686b704195c1e81965cd1a82654ce45feb2529bf7')
 check('live-jobs.json','67ab4736b4d068eabf69e02791431f8924ed01a3da6f2192ba5371c4988b009a')
 gold=load('blind/live.json');jobs=load('live-jobs.json');obs=lines('live-results.jsonl');req=lines('live-requests.jsonl')
 assert len(jobs)==682 and len(gold)==32
 profiles,tele=logs.analyze()
 if final:
  assert len(obs)==len(jobs)==len(req)
  assert not tele['snapshot']['issues'],tele['snapshot']
 rows=[];calls=[]
 for j,r in enumerate(obs):
  job=jobs[j];g=gold[r['i']];profile=profiles[j]
  assert j==r['j']==req[j]['j'] and job['q']==g['q'] and all(r[k]==v for k,v in job.items() if k!='q')
  assert r['size']>=g['min'] and not g['denied'] and not r['denied']
  assert len(req[j]['traces'])==len(profile['calls'])==len(r['calls'])
  for trace,c in zip(req[j]['traces'],profile['calls']):
   assert trace['body']['messages'][-1]['content']==g['q']
   if final:assert c['link']=='complete' and c['http']==trace['status']
   calls.append(c)
   if r['mode']=='original' and r['attempted']:
    fn=trace['reply']['choices'][0]['message']['tool_calls'][0]['function']
    assert fn['name']=='read_'+r['id'] and json.loads(fn['arguments'])==({} if r['arg'] is None else {'arg':r['arg']})
  if r['mode']=='adaptive':assert len(r['calls'])==int(r['action']=='defer')
  if r['mode']=='tuned':assert not r['calls']
  if r['mode'] in ('tuned','adaptive') and r['action']=='stop':assert not r['attempted']
  v=metric.inspect(r,g,profile)
  rows.append(v)
 assert len({(r['mode'],r['size'],r['i']) for r in rows})==len(rows)
 pauses=[float(line.split()[-1]) for line in (p/'run.log').read_text().splitlines() if line.startswith('pause ')]
 report=dict(freeze='71d5b98',observations=len(rows),calls=len(calls),sizes={},growth={},issues=tele['snapshot']['issues'],
  resources=dict(cooling=len(pauses),peak_pause=max(pauses,default=None),min_charge=min(r['percentage'] for r in rows),
     highest_pretrial=max(r['temperature'] for r in rows),ms=round(sum(r['ms'] for r in rows),2),
     connect_ms=round(sum(c['ms'] for c in calls),2),prefill_ms=sum(c.get('prefill_ms',0) for c in calls)))
 for size in (2,10,20):
  pool=[v for v in rows if v['size']==size]
  def part(select):
   return {m:summary([v for v in pool if v['mode']==m and select(v)]) for m in modes}
  s={k:part(f) for k,f in [('all',lambda r:True),('core',lambda r:r['introduced']==2),('added',lambda r:r['introduced']==size),('device',lambda r:r['origin']=='device'),('fixture',lambda r:r['origin']=='fixture'),('arguments',lambda r:r['needsArg'])]}
  if final:assert all(r['n']=={2:10,10:20,20:32}[size] for r in s['all'].values())
  s['pairs']={a+'-'+b:compare(pool,a,b) for a,b in itertools.combinations(modes,2)}
  s['mistakes']={m:dict(collections.Counter(v['expected']+' → '+(v['reason'] if v.get('error') else v['id']) for v in pool if v['mode']==m and not v['valid'])) for m in modes}
  s['negative_kinds']={m:dict(collections.Counter(v['kind']+' / '+v['reason'] for v in pool if v['mode']==m and not v['positive'])) for m in modes}
  report['sizes'][size]=s
 for a,b in ((2,10),(2,20),(10,20)):
  report['growth'][str(a)+'-'+str(b)]={m:metric.paired(*[[v for v in rows if v['size']==size and v['mode']==m] for size in [a,b]]) for m in modes}
 write('summary.json',report);write('telemetry.json',tele);write('scored.json',rows);write('profiles.json',profiles)
 print(len(rows),'trials',len(calls),'Connect requests',tele['snapshot'])
 for m,z in report['sizes'][20]['all'].items():
  print(m,z['complete'],'/',z['positive'],'bad',z['bad'],'n',z['n'],'calls',z['qwen'])
if __name__=='__main__':run('--partial' not in sys.argv)
