set -eo pipefail
shasum -a256 -c selective/frozen.sha256 variations/lock.sha256 >/dev/null
shasum -a256 candidate/{protocol.md,extra.txt,descriptions.json,tokenize.mjs,ids.json,export.py,spark.sh,test.sh,speed.mjs,prepare.py,train.py,train.json,locked.json,fields.json,names.json,words.mjs,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} candidate/{cross,jointrole,cross2,jointrole2}/{net.bin,tuned.onnx,run.json} rank/{engine.mjs,encoder.mjs,trainframes.txt} selective/{frozen.sha256,locked.json} >candidate/frozen.sha256
date -u >candidate/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - candidate/{cross,jointrole,cross2,jointrole2}/{net.bin,tuned.onnx} candidate/{locked.json,fields.json,names.json,words.mjs,engine.mjs,core.mjs,older.mjs,phone.sh,gate.py} | ssh -o ConnectTimeout=10 oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
