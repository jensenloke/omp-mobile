set -eo pipefail
shasum -a256 -c selective/frozen.sha256 variations/lock.sha256 >/dev/null
shasum -a256 span/{protocol.md,trainframes.txt,tokenize.mjs,ids.json,tags.json,export.py,spark.sh,test.sh,speed.mjs,prepare.py,train.py,train.json,labels.json,locked.json,encoder.mjs,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} span/{tagged,controlspan,tagged2,controlspan2}/{tag.bin,net.bin,tuned.onnx,run.json} selective/{frozen.sha256,locked.json} >span/frozen.sha256
date -u >span/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - span/{tagged,controlspan,tagged2,controlspan2}/{tag.bin,net.bin,tuned.onnx} span/{locked.json,encoder.mjs,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} | ssh -o ConnectTimeout=10 oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
