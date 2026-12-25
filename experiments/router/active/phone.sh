set -eo pipefail
shasum -a256 -c active/{design,assets,frozen,blind}.sha256 >/dev/null
for dir in a b;do cmp active/$dir/locked.sha256 active/$dir/spark.sha256;done
test "$(ssh -o ConnectTimeout=7 oppo-find-n5 'getprop ro.product.model')" = CPH2671
bash active/upload.sh >active/upload.log 2>&1
bash active/test.sh >active/phone.log 2>&1
bash active/legacy.sh >active/legacy.log 2>&1
bash active/finish.sh
