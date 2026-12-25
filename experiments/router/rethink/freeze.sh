set -eo pipefail
ssh dgx-spark 'cd ~/omp-rethink-v1; sha256sum resolve*/{net.bin,run.json,encoder.safetensors} train.py train.json ids.json names.json; cd ~/omp-cancel-v1; sha256sum revised/{net.bin,encoder.safetensors}' >rethink/spark.sha256
test $(wc -l <rethink/spark.sha256) -eq 12
head -10 rethink/spark.sha256 |(cd rethink && shasum -a256 -c -)
tail -2 rethink/spark.sha256 |(cd cancel && shasum -a256 -c -)
shasum -a256 -c revision/assets.sha256 >/dev/null
shasum -a256 rethink/{run.mjs,verifier.mjs,thermal.py,methods.json} rethink/{resolve,resolve2}/{net.bin,tuned.onnx} revision/{engine.mjs,flag.mjs,cuts.json} revision/intent/{net.bin,flag.bin,tuned.onnx} rank/{engine.mjs,ranker/net.bin,ranker/tuned.onnx,locked.json} cancel/{gate.json,revised/tuned.onnx,revised/net.bin} cascade/gate.json candidate/{words.mjs,names.json,fields.json} selective/{initial.json,encoder.mjs} vocab.txt >rethink/assets.sha256
shasum -a256 rethink/{protocol.md,train.py,train.json,prepare.py,lessons.txt,single.txt,tokenize.mjs,spark.sh,export.py,spark.sha256,assets.sha256} >rethink/frozen.sha256
date -u >rethink/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - rethink/{run.mjs,verifier.mjs,thermal.py,methods.json,assets.sha256} rethink/{resolve,resolve2}/{net.bin,tuned.onnx} |ssh -o ServerAliveInterval=30 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c rethink/assets.sha256'
