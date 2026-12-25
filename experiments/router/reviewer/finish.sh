set -eo pipefail
shasum -a256 -c reviewer/{frozen,blind,assets,receipt,legacy,extra-receipt}.sha256 >/dev/null
.venv/bin/python reviewer/analyze.py
.venv/bin/python reviewer/timing.py
.venv/bin/python reviewer/tools.py
python3 reviewer/report.py
node reviewer/check.mjs
