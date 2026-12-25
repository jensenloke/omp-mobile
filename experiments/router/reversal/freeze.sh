set -eo pipefail
shasum -a256 -c selective/frozen.sha256 variations/lock.sha256 >/dev/null
shasum -a256 reversal/{protocol.md,prepare.py,train.py,train.json,labels.json,locked.json,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} reversal/{swaploss,swapce,loss2,ce2}/{net.bin,tuned.onnx,run.json} selective/{frozen.sha256,locked.json} >reversal/frozen.sha256
date -u >reversal/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - reversal/{swaploss,swapce,loss2,ce2}/{net.bin,tuned.onnx} reversal/{locked.json,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} | ssh -o ConnectTimeout=10 oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
