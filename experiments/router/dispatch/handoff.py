"""Check what the reviewer sent to Qwen, and what it handled successfully instead.

Use the paired flat arm as an observed comparison. No simulated timings or calls.
This is an exploratory decomposition after the primary comparison was frozen.
"""
import collections
import json
from pathlib import Path
from statistics import median
import sys

P = Path('dispatch')
def read(fname):
    return json.loads((P / fname).read_text())
def lines(fname):
    return [json.loads(s) for s in (P / fname).read_text().splitlines()]
def med(xs):
    return round(median(xs), 3) if xs else None
def group(rows):
    return dict(n=len(rows), pos=sum(x['positive'] for x in rows),
                correct_reads=sum(x['complete'] for x in rows),
                correct_skips=sum(x['clean'] for x in rows),
                errors=sum(bool(x.get('error')) for x in rows),
                wrong_reads=sum(x['bad'] for x in rows), attempts=sum(x['attempted'] for x in rows),
                device_ok=sum(x['complete'] and x['origin']=='device' for x in rows),
                fixture_ok=sum(x['complete'] and x['origin']=='fixture' for x in rows),
                valid=sum(x['valid'] for x in rows),
                median_all_ms=med([x['ms'] for x in rows]),
                median_success_ms=med([x['ms'] for x in rows if x['complete']]))
def paired(pairs):
    both=[(a,b) for a,b in pairs if a['complete'] and b['complete']]
    warm=[(a,b) for a,b in both if not a['cold'] and not b['cold']]
    comparable=[(a,b) for a,b in warm if a['plugged']==b['plugged']]
    def times(items):
        return dict(n=len(items), new_ms=med([a['ms'] for a,b in items]),
                    control_ms=med([b['ms'] for a,b in items]),
                    median_saved_ms=med([b['ms']-a['ms'] for a,b in items]),
                    faster=sum(a['ms']<b['ms'] for a,b in items))
    return dict(n=len(pairs), new=group([a for a,b in pairs]), control=group([b for a,b in pairs]),
                wins=sum(a['valid'] and not b['valid'] for a,b in pairs),
                losses=sum(b['valid'] and not a['valid'] for a,b in pairs),
                shared=times(both),warm=times(warm),warm_same_plug=times(comparable),
                control_only_calls=sum(not a['calls'] and bool(b['calls']) for a,b in pairs),
                new_only_calls=sum(bool(a['calls']) and not b['calls'] for a,b in pairs))

def run(final):
    rows=read('scored.json')
    traces=lines('live-requests.jsonl')
    profiles=read('profiles.json')
    if final: assert len(rows)==len(traces)==len(profiles)==682
    table={(r['size'],r['i'],r['mode']):r for r in rows}
    assert len(table)==len(rows)
    by_size={}
    for size in (2,10,20):
        def matching(m,other):
            return [(v,table[s,i,other]) for (s,i,k),v in table.items()
                    if s==size and k==m and (s,i,other) in table]
        new=[v for (s,i,k),v in table.items() if k=='adaptive' and s==size]
        matches=matching('adaptive','flat')
        handed=[(a,b) for a,b in matches if a['action']=='defer']
        for a,b in handed:
            req1,req2=[traces[x['j']]['traces'] for x in (a,b)]
            assert len(req1)==len(req2)==1
            assert req1[0]['body']==req2[0]['body']
        for a in new:
            assert a['action'] in ['direct','stop','defer']
            if a['action']=='stop':
                assert not a['attempted'] and not a['calls'] and a['stage']=='abstain'
            if a['action']=='direct':
                assert not a['calls'] and a['id'] in a['top'][:2]
            if a['action']=='defer':assert len(a['calls'])==1
        same=matching('adaptive','tuned')
        diffs=sum((a['action'],a['mini'])!=(b['action'],b['mini']) for a,b in same)
        if final: assert len(new)==len(matches)==len(same)=={2:10,10:20,20:32}[size]
        by_size[size]=dict(actions={name:group([r for r in new if r['action']==name])
                         for name in ['direct','stop','defer']},
            positive_referrals=group([r for r in new if r['positive'] and r['calls']]),
            negative_referrals=group([r for r in new if not r['positive'] and r['calls']]),
            by_action_vs_flat={name:paired([(a,b) for a,b in matches if a['action']==name])
                               for name in ['direct','stop','defer']},
            versus={k:paired(matching('adaptive',k)) for k in ('hybrid','flat','original','tuned')},
            reviewer_disagreement=diffs,identical_referral_requests=len(handed),
            wrong_routes=dict(collections.Counter((x['action']+' / '+x['expected']+' to '+x['id'])
                                for x in new if x['bad'])))
    report=dict(observations=len(rows),sizes=by_size,method='Shared timings use verified complete positives only. Wins and losses also include clean skips.')
    (P/'handoff.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Checked',len(rows),'observations')
if __name__=='__main__':run('--partial' not in sys.argv)
