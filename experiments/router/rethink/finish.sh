set -eo pipefail
shasum -a256 -c rethink/{design,frozen,blind,assets,receipt,legacy,extra-receipt}.sha256 >/dev/null
cmp rethink/locked.sha256 rethink/spark.sha256
.venv/bin/python rethink/analyze.py
.venv/bin/python rethink/breakdown.py
.venv/bin/python rethink/tools.py
python3 rethink/report.py
node rethink/check.mjs
.venv/bin/python rethink/timing.py
