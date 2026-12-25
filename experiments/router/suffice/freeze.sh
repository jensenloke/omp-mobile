set -eo pipefail
ssh dgx-spark 'cd ~/omp-suffice-v1; sha256sum */{net.bin,flag.bin,run.json} scope*/encoder.safetensors train.py train.json ids.json labels.json; cd ~/omp-revision-v1; sha256sum intent/{net.bin,encoder.safetensors}' >suffice/spark.sha256
test $(wc -l <suffice/spark.sha256) -eq 17
head -15 suffice/spark.sha256 |(cd suffice && shasum -a256 -c -)
tail -2 suffice/spark.sha256 |(cd revision && shasum -a256 -c -)
cmp suffice/frozen/net.bin revision/intent/net.bin
shasum -a256 -c whole/assets.sha256 >/dev/null
shasum -a256 suffice/{run.mjs,engine.mjs,flag.mjs,thermal.py,methods.json} suffice/{scope,scope2}/{net.bin,flag.bin,tuned.onnx} suffice/frozen/flag.bin revision/{cuts.json,intent/net.bin,intent/flag.bin,intent/tuned.onnx} whole/{single.mjs,full/tuned.onnx,full/net.bin} reviewer/judge/{net.bin,tuned.onnx} rank/{engine.mjs,locked.json} rethink/{verifier.mjs,resolve/tuned.onnx,resolve/net.bin} candidate/{words.mjs,names.json,fields.json} selective/{initial.json,encoder.mjs} vocab.txt >suffice/assets.sha256
shasum -a256 suffice/{protocol.md,train.py,train.json,prepare.py,lessons.txt,tokenize.mjs,spark.sh,export.py,spark.sha256,assets.sha256} >suffice/frozen.sha256
date -u >suffice/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - suffice/{run.mjs,engine.mjs,flag.mjs,thermal.py,methods.json,assets.sha256} suffice/{scope,scope2}/{net.bin,flag.bin,tuned.onnx} suffice/frozen/flag.bin |ssh -o ServerAliveInterval=30 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c suffice/assets.sha256'
