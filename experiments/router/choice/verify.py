"""Check published counts and the paired comparisons without private prompts."""
import json
from pathlib import Path
s=json.loads(Path(__file__).with_name('summary.json').read_text())
for name in ('connect','regex','mini','hybrid','original'):
 a=s[name]
 assert a['n']==24 and sum(a['outcomes'].values())==24
 assert a['complete']==sum(a['outcomes'].get(k,0) for k in ('exact','extra'))
 assert a['complete']<=a['reads']<=24
 assert a['byKind']['cancel']['n']==4
 for t in ['byKind','byPath']:
  for key in ('complete','calls','reads','n'):
   assert sum(b[key] for b in a[t].values())==a[key]
assert s['connect']['calls']==24 and not s['mini']['calls'] and not s['regex']['calls']
assert s['hybrid']['calls']+s['mini']['reads']==24
assert s['paired']['all']['n']==s['paired']['fallback']['n']+s['paired']['miniHits']['n']
for m,d in s['vsOriginal'].items():
 assert sum(d.values())==20
 assert d.get('both',0)+d.get('gain',0)==s[m]['complete']
 assert d.get('both',0)+d.get('loss',0)==s['original']['complete']
for m,a in s['inference'].items():
 assert a['cold']['n']+a['warm']['n']==s[m]['calls']
assert 0<s['deviceC'][0]<=s['deviceC'][1]<39
print('Verified method, coverage, outcome, read and fallback totals.')
