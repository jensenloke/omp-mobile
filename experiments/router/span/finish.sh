set -eo pipefail
python3 span/verify.py
python3 span/audit.py
.venv/bin/python -W ignore span/analyze.py >span/analysis.log
python3 span/localize.py >span/localization.log
python3 span/diagnose.py
python3 span/validate.py
python3 span/report.py
node span/check.mjs
shasum -a256 -c span/{frozen,blind}.sha256 >/dev/null
