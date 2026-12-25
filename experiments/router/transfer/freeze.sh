set -eo pipefail
shasum -a256 -c selective/frozen.sha256 variations/lock.sha256 >/dev/null
shasum -a256 transfer/{protocol.md,prepare.py,train.py,train.json,labels.json,locked.json,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} transfer/{simple,repeat,expanded,replicate}/{net.bin,tuned.onnx,run.json} selective/{frozen.sha256,locked.json} >transfer/frozen.sha256
date -u >transfer/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - transfer/{simple,repeat,expanded,replicate}/{net.bin,tuned.onnx} transfer/{locked.json,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} | ssh -o ConnectTimeout=10 oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
