set -eo pipefail
shasum -a256 -c selective/frozen.sha256 variations/lock.sha256 >/dev/null
shasum -a256 rank/{protocol.md,trainframes.txt,tokenize.mjs,ids.json,tags.json,export.py,spark.sh,test.sh,speed.mjs,prepare.py,train.py,train.json,labels.json,locked.json,encoder.mjs,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} rank/{ranker,nonece,ranker2,nonece2}/{net.bin,tuned.onnx,run.json} selective/{frozen.sha256,locked.json} >rank/frozen.sha256
date -u >rank/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - rank/{ranker,nonece,ranker2,nonece2}/{net.bin,tuned.onnx} rank/{locked.json,encoder.mjs,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} | ssh -o ConnectTimeout=10 oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
