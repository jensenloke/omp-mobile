set -eo pipefail
(cd candidate && shasum -a256 -c spark.sha256 >/dev/null)
shasum -a256 -c candidate/{frozen,blind}.sha256 >/dev/null
python3 candidate/verify.py
.venv/bin/python -W ignore candidate/roles.py >candidate/roles.log
.venv/bin/python -W ignore candidate/analyze.py >candidate/analysis.log
.venv/bin/python candidate/diagnose.py >candidate/diagnostics.log
python3 candidate/overlap.py >candidate/overlap.log
python3 candidate/validate.py
python3 candidate/report.py
node candidate/check.mjs
