set -eo pipefail
ssh dgx-spark 'cd ~/omp-reviewer-v1; sha256sum judge*/{net.bin,run.json,encoder.safetensors} train.py train.json ids.json names.json; cd ~/omp-rethink-v1; sha256sum resolve/{net.bin,encoder.safetensors}' >reviewer/spark.sha256
test $(wc -l <reviewer/spark.sha256) -eq 12
head -10 reviewer/spark.sha256 |(cd reviewer && shasum -a256 -c -)
tail -2 reviewer/spark.sha256 |(cd rethink && shasum -a256 -c -)
shasum -a256 -c rethink/assets.sha256 >/dev/null
shasum -a256 reviewer/{run.mjs,single.mjs,thermal.py,methods.json} reviewer/{judge,judge2}/{net.bin,tuned.onnx} revision/{engine.mjs,flag.mjs,cuts.json} revision/intent/{net.bin,flag.bin,tuned.onnx} rank/{engine.mjs,ranker/net.bin,ranker/tuned.onnx,locked.json} cancel/{gate.json,revised/tuned.onnx,revised/net.bin} rethink/{verifier.mjs,resolve/tuned.onnx,resolve/net.bin} cascade/gate.json candidate/{words.mjs,names.json,fields.json} selective/{initial.json,encoder.mjs} vocab.txt >reviewer/assets.sha256
shasum -a256 reviewer/{protocol.md,train.py,train.json,propose.mjs,tokenize.mjs,spark.sh,export.py,spark.sha256,assets.sha256} >reviewer/frozen.sha256
date -u >reviewer/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - reviewer/{run.mjs,single.mjs,thermal.py,methods.json,assets.sha256} reviewer/{judge,judge2}/{net.bin,tuned.onnx} |ssh -o ServerAliveInterval=30 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c reviewer/assets.sha256'
