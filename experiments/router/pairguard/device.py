"""Validate replication and the acceptance criteria on the Find N5."""
import json,statistics
from pathlib import Path
p=Path(__file__).resolve().parent
def read(k):return json.loads((p/(k+'.json')).read_text())
speed=read('speed')
assert speed['arch']=='arm64' and not speed['local'] and read('local/speed')['local']
mac,phone=read('local/scores'),read('scores')
assert len(mac)==len(phone)==2112
report={'device':'CPH2671','batteryC':[min(speed['temperatures']),max(speed['temperatures'])]}
for k in ['d','actions']:
 report[k+'Differences']={m:sum(a[k][m]!=b[k][m] for a,b in zip(mac,phone)) for m in read('methods')}
a,b=read('local/legacy'),read('legacy')
assert len(a)==len(b)==2112
report['toolDifferences']={m:sum(x[m]!=y[m] for x,y in zip(a,b)) for m in ['regex','tfidf']}
s=read('summary');base=s['updated']
out=report['criteria']={}
D=read('test')
for k in ['control','guard','guard2']:
 v=s[k]
 out[k]=dict(fewerWrong=v['all']['wrong']<base['all']['wrong'],
             retainsCorrect=v['all']['correct']>=.95*base['all']['correct'],
             cancellations=v['cancelled']['unwanted']<=base['cancelled']['unwanted'],
             incomplete=v['partial']['unwanted']<=base['partial']['unwanted'])
for k in ['updated','control','guard','guard2']:
 errors={}
 for q,r in zip(D,phone):
  if q['field'] or r['d'][k]=='pass':continue
  frame=str(q['frame'])
  errors[frame]=errors.get(frame,0)+1
 assert sum(errors.values())==s[k]['all']['unwanted']
 report[k+'UnwantedByFrame']=errors
times=speed['times']
assert len(times)==6 and all(len(t)==320 for t in times.values())
report['pairedMedianMsVsActive']={m:statistics.median(x-y for x,y in zip(t,times['updated'])) for m,t in times.items()}
report['maximumMs']={m:max(t) for m,t in times.items()}
(p/'device.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
