set -eo pipefail
shasum -a256 -c revision/{frozen,blind,assets,receipt}.sha256 >/dev/null
.venv/bin/python revision/audit.py
.venv/bin/python revision/analyze.py
python3 revision/report.py
python3 revision/sensitivity.py
node revision/check.mjs
.venv/bin/python revision/matched.py
shasum -a256 -c revision/{legacy,extra-receipt}.sha256 >/dev/null
.venv/bin/python revision/tools.py
