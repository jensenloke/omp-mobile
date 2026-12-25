set -eo pipefail
python3 reversal/verify.py
.venv/bin/python -W ignore reversal/analyze.py >reversal/results.txt
python3 reversal/inspect_pairs.py >reversal/inspection.txt
python3 reversal/overlap.py
python3 reversal/validate.py
python3 reversal/report.py
node reversal/check.mjs
shasum -a256 reversal/{swaploss,swapce,loss2,ce2,focus,pairs,fields,seed2,prior,contrast,plain,fixed,cost4,div4,divce,div12,expanded,repeat,replicate,simple,older0,older1,older2,older3,older4,speed,overlap,breakdown,choices,forced,summary}.json reversal/{thermal.jsonl,checked.txt,report.html,decisions.csv,analyze.py,inspect_pairs.py,overlap.py,report.py,verify.py,validate.py,speed.mjs,check.mjs,README.md} >reversal/evidence.sha256
shasum -a256 -c reversal/{frozen,blind,evidence}.sha256 >/dev/null
wc -l reversal/decisions.csv
tail -4 reversal/results.txt
