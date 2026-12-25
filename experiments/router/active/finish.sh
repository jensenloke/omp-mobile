set -eo pipefail
shasum -a256 -c active/{frozen,blind,assets}.sha256 >/dev/null
if [[ ${1:-} == --local ]];then
 shasum -a256 -c active/local/receipt.sha256 >/dev/null
else
 shasum -a256 -c active/{receipt,legacy,extra-receipt}.sha256 >/dev/null
fi
.venv/bin/python active/analyze.py "$@"
.venv/bin/python active/timing.py "$@"
.venv/bin/python active/tools.py "$@"
python3 active/report.py "$@"
node active/check.mjs "$@"
python3 active/verify.py "$@"
