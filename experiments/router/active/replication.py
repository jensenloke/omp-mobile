"""Compare the two frozen runs and count changes in outcomes without prompt text."""
import json
from pathlib import Path
from collections import Counter
p=Path(__file__).resolve().parent
def read(name):
    return json.loads((p/(name+'.json')).read_text())
mac,phone=read('local/scores'),read('scores')
speed=read('speed')
assert speed['arch']=='arm64' and not speed['local'] and read('local/speed')['local']
data=read('test')
assert len(data)==len(mac)==len(phone)==2112
report={'device':'CPH2671','n':len(data),'batteryC':[min(speed['temperatures']),max(speed['temperatures'])]}
report['decisionDifferences']={k:sum(a['d'][k]!=b['d'][k] for a,b in zip(mac,phone)) for k in read('methods')}
report['pathDifferences']={k:sum(a['actions'][k]!=b['actions'][k] for a,b in zip(mac,phone)) for k in read('methods')}
legacy=read('legacy')
local=read('local/legacy')
assert len(legacy)==len(local)==len(data)
report['toolDifferences']={k:sum(a[k]!=b[k] for a,b in zip(legacy,local)) for k in ['regex','tfidf']}
def outcome(answer,expected):
    if answer=='pass':return 'abstain'
    return 'correct' if answer==expected else 'wrong'
for k in ['updated','updated2']:
    counts=Counter()
    for d,r in zip(data,phone):
        if not d['field']:continue
        expected=d['label']+'.'+d['field']
        a,b=[outcome(r['d'][key],expected) for key in ['previous',k]]
        counts[a+' to '+b]+=1
    assert sum(counts.values())==1344
    report[k]=dict(sorted(counts.items()))
(p/'replication.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
