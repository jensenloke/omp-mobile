"""Score exactly one frozen observation per method, question and size. No raw questions leave the lab."""
from pathlib import Path
import collections as C, json,math,statistics as S,itertools,sys,hashlib
P=Path('scale')
def load(path):return json.loads((P/path).read_text())
def lines(path):return [json.loads(s) for s in (P/path).read_text().splitlines()]
def pct(a,n):
 if not n:return None
 p=a/n;z=1.959964
 t=(p+z*z/(2*n))/(1+z*z/n);s=z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/(1+z*z/n)
 return [round(max(0,t-s),4),round(min(1,t+s),4)]
def latency(rows,attr='ms'):
 v=sorted(r[attr] for r in rows if r.get(attr)!=None)
 if not v:return {'n':0,'median':None,'p95':None}
 return {'n':len(v),'median':round(S.median(v),2),'p95':round(v[math.ceil(.95*len(v))-1],2)}
def sign(w,l):
 n=w+l
 return round(min(1.,sum(math.comb(n,i) for i in range(min(w,l)+1))*2/(2**n)),5)
def paired(a,b):
 a={r['i']:r for r in a if r['positive']};b={r['i']:r for r in b if r['positive']}
 both=sorted(a.keys()&b.keys())
 win=sum(a[i]['complete'] and not b[i]['complete'] for i in both)
 loss=sum(b[i]['complete'] and not a[i]['complete'] for i in both)
 shared=[i for i in both if a[i]['complete'] and b[i]['complete']]
 warm=[i for i in shared if not a[i]['cold'] and not b[i]['cold']]
 def time(ids):
  return dict(left=latency([a[i] for i in ids]),right=latency([b[i] for i in ids]),delta=latency([dict(ms=a[i]['ms']-b[i]['ms']) for i in ids]))
 return dict(n=len(both),left_only=win,right_only=loss,p=sign(win,loss),shared=time(shared),shared_warm=time(warm))
def inspect(r,g,profile):
 positive=g['id']!='skip'
 arg=g['arg']
 if g['id'] in ('recent','largest','biggest') and arg is not None: arg=int(arg)
 selected=positive and r['id']==g['id']
 bound=selected and 'arg' in r and r['arg']==arg and r['stage'] in ('execution','verification','answer','proposed')
 verified=r['verified'] and r['stage']=='answer' and not r.get('error')
 if verified: assert r['attempted'] and (r['fixtureExact'] is True if r['id'] not in DEVICE else r['fixtureExact'] is None)
 complete=bound and verified and set(g['fields'])<=set(r['fields'])
 exact=complete and set(g['fields'])==set(r['fields'])
 clean=(not positive and not r['attempted'] and r['stage']==('denied' if g['denied'] else 'abstain') and not r.get('error'))
 bad=r['attempted'] and not bound
 if complete:reason='exact' if exact else 'extra_fields'
 elif clean:reason='clean_skip'
 elif r.get('error'):
  err=r['error']
  if r['stage']=='argument':reason='argument'
  elif r['stage'] in ('execution','verification'):reason=r['stage']
  elif 'HTTP' in err:reason=err
  elif err in ('fetch failed','The operation was aborted due to timeout'):reason='transport'
  elif err in ('Invalid arguments','Unexpected arguments'):reason='invalid_schema'
  else:reason='response_format'
 elif r['stage']=='proposed':reason='correct_proposal' if bound else 'wrong_proposal'
 elif not positive:reason='unnecessary_read'
 elif r['id']=='skip':reason='missed'
 elif not selected:reason='wrong_tool'
 elif not bound:reason='wrong_argument'
 else:reason='incomplete'
 return dict(**r,positive=positive,expected=g['id'],kind=g['kind'],needsArg=arg is not None,
             origin='negative' if not positive else 'device' if g['id'] in DEVICE else 'fixture',
             introduced=g['min'],selected=selected,bound=bound,complete=complete,exact=exact,clean=clean,
             bad=bad,cold=any((c.get('load_ms') or 0)>0 for c in profile['calls']),
             reason=reason,valid=complete or clean,call_count=len(r['calls']))
def summarize(rows):
 pos=[r for r in rows if r['positive']];neg=[r for r in rows if not r['positive']]
 ag=[r for r in pos if r['needsArg']];calls=[r for r in rows if r['calls']]
 add=lambda k,rs=rows:sum(bool(x.get(k)) for x in rs)
 comp=[r for r in pos if r['complete']]
 return dict(n=len(rows),positive=len(pos),negative=len(neg),selected=add('selected'),bound=add('bound'),arg_n=len(ag),
    arg_selected=add('selected',ag),arg_ok=add('bound',ag),arg_complete=add('complete',ag),
    complete=len(comp),ci=pct(len(comp),len(pos)),exact=add('exact'),clean=add('clean'),bad=add('bad'),
    wrong_pos=add('bad',pos),unnecessary=add('bad',neg),attempted=add('attempted'),verified=add('verified'),
    qwen=len(calls),requests=sum(r['call_count'] for r in rows),errors=add('error'),
    direct=sum(not r['calls'] and r.get('mini','skip')!='skip' for r in rows),
    right_direct=sum(not r['calls'] and r.get('mini')==r['expected'] for r in pos),
    direct_ms=latency([r for r in comp if not r['calls'] and r['mode'] in ('mini','hybrid')]),
    fallback_ms=latency([r for r in comp if r['mode']=='hybrid' and r['calls']]),
    shortlist_hit=sum(r['expected'] in r.get('top',[]) for r in pos),
    outcomes=dict(C.Counter(r['reason'] for r in rows)),all_ms=latency(rows),completed_ms=latency(comp),positive_ms=latency(pos),
    cold_ms=latency([r for r in calls if r['cold']]),warm_ms=latency([r for r in calls if not r['cold']]),
    mini_ms=latency(rows,'miniMs'),exec_ms=latency(rows,'executionMs'))
DEVICE={'battery','storage','memory','model','android','chipset','sdk'}
MODES=['original','flat','rules','mini','hybrid','hierarchy','shortlist']
def run(final):
 gold=load('blind/live.json');jobs=load('live-jobs.json');observations=lines('live-results.jsonl');profiles=load('profiles.json')
 assert len(jobs)==364 and len(gold)==26
 assert hashlib.sha256((P/'blind/live.json').read_bytes()).hexdigest()=='a78b8dd5c14d696c3a64f7ee2411b65e682ae94ea62ed1696d5715ead0345004'
 if final:assert len(observations)==len(jobs)
 rows=[];probes=[]
 for j,r in enumerate(observations):
  assert j==r['j'] and all(r[k]==v for k,v in jobs[j].items() if k!='q')
  g=gold[r['i']]
  assert jobs[j]['q']==g['q'] and r['size']>=g['min'] and g['denied']==r['denied']
  v=inspect(r,g,profiles[str(j)])
  (rows if r['style']=='full' else probes).append(v)
 assert len(set((r['size'],r['mode'],r['i']) for r in rows))==len(rows)
 report={'frozen_commit':'38f3fb6','observed':len(rows),'probes':len(probes),'sizes':{},'scaling':{},'sensitivity':{}}
 pauses=[float(line.split()[-1]) for line in (P/'run.log').read_text().splitlines() if line.startswith('pause ')]
 report['thermal']=dict(pauses=len(pauses),hottest_pause=max(pauses,default=None),
     lowest_charge=min(r['percentage'] for r in observations),highest_pretrial=max(r['temperature'] for r in observations))
 for size in (2,10,20):
  s=[x for x in rows if x['size']==size];arms={m:[x for x in s if x['mode']==m] for m in MODES}
  if final:assert all(len(v)=={2:8,10:16,20:26}[size] for v in arms.values())
  def counts(part):return {m:summarize([x for x in v if part(x)]) for m,v in arms.items()}
  cuts={k:counts(f) for k,f in [('all',lambda x:True),('core',lambda x:x['introduced']==2),('added',lambda x:x['introduced']==size),('device',lambda x:x['origin']=='device'),('fixture',lambda x:x['origin']=='fixture'),('arguments',lambda x:x['needsArg'])]}
  cuts['pairs']={a+'-'+b:paired(arms[a],arms[b]) for a,b in itertools.combinations(MODES,2)}
  cuts['confusion']={m:dict(C.Counter(x['expected']+' → '+(x['id'] if not x.get('error') else x['reason']) for x in v if not x['valid'])) for m,v in arms.items()}
  cuts['negative']={m:{x['kind']:x['reason'] for x in v if not x['positive']} for m,v in arms.items()}
  report['sizes'][size]=cuts
  report['sensitivity'][size]={k:summarize([x for x in (s if k=='full' else probes) if x['style']==k and x['mode']=='flat' and x['i']<2 and x['size']==size]) for k in ['full','standard','short','reverse'] if k!='standard' or size==2}
 for left,right in [(2,10),(2,20),(10,20)]:
  report['scaling'][str(left)+'-'+str(right)]={m:paired(*[[x for x in rows if x['size']==size and x['mode']==m] for size in (left,right)]) for m in MODES}
 (P/'summary.json').write_text(json.dumps(report,indent=1,ensure_ascii=False)+'\n')
 (P/'scored.json').write_text(json.dumps(rows+probes))
 print(len(rows),'full and',len(probes),'probes')
 for m,v in report['sizes'][20]['all'].items():print(m,'complete',v['complete'],'/',v['positive'],'bad',v['bad'],'outcomes',v['outcomes'])
if __name__=='__main__':run('--partial' not in sys.argv)
