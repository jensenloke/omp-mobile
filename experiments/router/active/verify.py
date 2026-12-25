import json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
p=root/'local' if '--local' in sys.argv else root
s=json.loads((p/'summary.json').read_text())
assert set(s)==set(json.loads((root/'methods.json').read_text()))
for k,a in s.items():
 for group,parts in dict(cancelled=['cancel','withdraw'],changed=['switch','restore'],single=['reject','mention'],ordinary=['clean','typo'],all=['cancelled','changed','keep','single','both','extra','only','ordinary','guard']).items():
  for metric in a[group]:
   assert a[group][metric]==sum(a[x][metric] for x in parts),(k,group,metric)
 assert a['all']['n']==2112 and a['changed']['n']==a['cancelled']['n']==448
 assert a['endings']<=min(a['keep']['correct'],a['switch']['correct'],320-a['cancel']['unwanted'])
 assert a['pairs']<=min(a['restore']['correct'],128-a['withdraw']['unwanted'])
 for d in (x for x in a.values() if isinstance(x,dict)):
  assert d['n']==sum(d[z] for z in ['checks','blocked','direct','defer'])
  assert d['direct']==d['correct']-d['checkedRight']+d['directWrong']+d['uncheckedBad']
for x,y in [('previous','secondOnly'),('firstOnly','updated')]:
 for g in ['all','cancelled','changed','keep','both','ordinary']:
  for m in ['checks','direct','blocked','defer','uncheckedBad']:
   assert s[x][g][m]==s[y][g][m]
print('Verified paired review decisions and all outcome totals')
