set -eo pipefail
shasum -a256 -c cancel/{frozen,blind,assets,receipt}.sha256 >/dev/null
.venv/bin/python cancel/analyze.py
python3 cancel/diagnose.py
python3 cancel/report.py
node cancel/check.mjs
