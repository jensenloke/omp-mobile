set -eo pipefail
shasum -a256 -c pairguard/{assets,frozen,blind}.sha256 >/dev/null
test "$(ssh -o ConnectTimeout=6 oppo-find-n5 'getprop ro.product.model')" = CPH2671
COPYFILE_DISABLE=1 tar --no-xattrs -cf - pairguard/{run.mjs,single.mjs,thermal.py,methods.json,assets.sha256} pairguard/b/{guard,guard2,control}/{net.bin,tuned.onnx} |ssh -o ServerAliveInterval=40 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c pairguard/assets.sha256'
bash pairguard/test.sh
bash pairguard/legacy.sh
bash pairguard/finish.sh
