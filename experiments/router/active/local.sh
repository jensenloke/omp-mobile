set -eo pipefail
mkdir -p active/local
shasum -a256 -c active/{frozen,assets,blind}.sha256 >/dev/null
node active/run.mjs --local
sed 's|active/legacy.json|active/local/legacy.json|' active/legacy.mjs >active/local-legacy.mjs
node active/local-legacy.mjs
shasum -a256 active/local/{scores,speed,legacy}.json >active/local/receipt.sha256
bash active/finish.sh --local
