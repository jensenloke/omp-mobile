set -eo pipefail
python3 balanced/verify.py
.venv/bin/python -W ignore balanced/analyze.py >balanced/results.txt
.venv/bin/python -W ignore balanced/diagnose.py
python3 balanced/report.py
node balanced/check.mjs
python3 - <<'PY'
import json,statistics
from pathlib import Path
p=Path('balanced')
s=json.loads((p/'speed.json').read_text())
assert all(len(a)==320 for a in s['out'].values())
print({k:round(statistics.median(v),3) for k,v in s['out'].items()})
checks=(p/'checked.txt').read_text().splitlines();assert len(checks)==70 and all(x.endswith(': OK') for x in checks)
print('Verified 70 phone assets.')
print('Temperature range',min(json.loads(x)[1] for x in open(p/'thermal.jsonl')),max(s['temp']))
PY
shasum -a256 balanced/{expanded,repeat,simple,replicate,focus,pairs,fields,seed2,div4,cost4,plain,fixed,divce,div12,prior,contrast,older0,older1,older2,older3,older4,speed,diagnostics,choices,summary}.json balanced/{thermal.jsonl,checked.txt,report.html,decisions.csv,reversals.csv,analyze.py,diagnose.py,report.py,check.mjs,verify.py,speed.mjs} >balanced/evidence.sha256
shasum -a256 -c selective/frozen.sha256 balanced/{frozen,blind,evidence}.sha256 >/dev/null
wc -l balanced/decisions.csv; tail -1 balanced/results.txt
