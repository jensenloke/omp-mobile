set -eo pipefail
(cd rank && shasum -a256 -c spark.sha256 >/dev/null)
shasum -a256 -c rank/{frozen,blind}.sha256 >/dev/null
python3 rank/verify.py
.venv/bin/python -W ignore rank/analyze.py >rank/analysis.log
python3 rank/detailed.py >rank/detailed.log
python3 rank/ordinal.py >rank/ordinal.log
python3 rank/validate.py
python3 rank/strata.py
python3 rank/report.py
node rank/check.mjs
