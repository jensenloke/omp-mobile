set -eo pipefail
shasum -a256 -c whole/{design,frozen,blind,assets,receipt,legacy,extra-receipt}.sha256 >/dev/null
cmp whole/locked.sha256 whole/spark.sha256
.venv/bin/python whole/analyze.py
.venv/bin/python whole/timing.py
.venv/bin/python whole/tools.py
python3 whole/report.py
node whole/check.mjs
