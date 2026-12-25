set -eo pipefail
shasum -a256 -c suffice/{frozen,blind,assets,receipt,legacy,extra-receipt}.sha256 >/dev/null
.venv/bin/python suffice/analyze.py
.venv/bin/python suffice/timing.py
.venv/bin/python suffice/tools.py
python3 suffice/report.py
node suffice/check.mjs
