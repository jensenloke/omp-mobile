set -eo pipefail
ssh dgx-spark 'cd ~/omp-whole-v1; sha256sum full*/{net.bin,run.json,encoder.safetensors} train.py train.json ids.json names.json; cd ~/omp-reviewer-v1; sha256sum judge/{net.bin,encoder.safetensors}' >whole/spark.sha256
test $(wc -l <whole/spark.sha256) -eq 12
head -10 whole/spark.sha256 |(cd whole && shasum -a256 -c -)
tail -2 whole/spark.sha256 |(cd reviewer && shasum -a256 -c -)
shasum -a256 -c reviewer/assets.sha256 >/dev/null
shasum -a256 whole/{run.mjs,single.mjs,thermal.py,methods.json} whole/{full,full2}/{net.bin,tuned.onnx} reviewer/{judge,judge2}/{net.bin,tuned.onnx} revision/{engine.mjs,flag.mjs,cuts.json} revision/intent/{net.bin,flag.bin,tuned.onnx} rank/{engine.mjs,ranker/net.bin,ranker/tuned.onnx,locked.json} cancel/{gate.json,revised/tuned.onnx,revised/net.bin} rethink/{verifier.mjs,resolve/tuned.onnx,resolve/net.bin} cascade/gate.json candidate/{words.mjs,names.json,fields.json} selective/{initial.json,encoder.mjs} vocab.txt >whole/assets.sha256
shasum -a256 whole/{protocol.md,train.py,train.json,prepare.py,lessons.txt,extra.txt,propose.mjs,tokenize.mjs,spark.sh,export.py,spark.sha256,assets.sha256} >whole/frozen.sha256
date -u >whole/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - whole/{run.mjs,single.mjs,thermal.py,methods.json,assets.sha256} whole/{full,full2}/{net.bin,tuned.onnx} |ssh -o ServerAliveInterval=30 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c whole/assets.sha256'
