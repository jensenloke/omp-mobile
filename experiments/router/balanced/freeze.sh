set -eo pipefail
shasum -a256 -c selective/frozen.sha256 variations/lock.sha256 >/dev/null
shasum -a256 balanced/{protocol.md,prepare.py,train.py,train.json,labels.json,locked.json,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} balanced/{focus,pairs,fields,seed2}/{net.bin,tuned.onnx,run.json} selective/{frozen.sha256,locked.json} >balanced/frozen.sha256
date -u >balanced/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - balanced/{focus,pairs,fields,seed2}/{net.bin,tuned.onnx} balanced/{locked.json,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} | ssh -o ConnectTimeout=10 oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
