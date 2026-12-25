set -eo pipefail
ssh dgx-spark 'cd ~/omp-active-a-v1; sha256sum lead*/{net.bin,flag.bin,run.json,encoder.safetensors} train.py train.json ids.json labels.json; cd ~/omp-suffice-v1; sha256sum scope/{net.bin,encoder.safetensors}' >active/a/spark.sha256
ssh dgx-spark 'cd ~/omp-active-b-v1; sha256sum audit*/{net.bin,run.json,encoder.safetensors} train.py train.json ids.json names.json; cd ~/omp-whole-v1; sha256sum full/{net.bin,encoder.safetensors}' >active/b/spark.sha256
test $(wc -l <active/a/spark.sha256) -eq 14
test $(wc -l <active/b/spark.sha256) -eq 12
for k in a b;do sed '$d' active/$k/spark.sha256|sed '$d'|(cd active/$k && shasum -a256 -c -);done
tail -2 active/a/spark.sha256 |(cd suffice && shasum -a256 -c -)
tail -2 active/b/spark.sha256 |(cd whole && shasum -a256 -c -)
shasum -a256 -c suffice/assets.sha256 >/dev/null
shasum -a256 active/{run.mjs,engine.mjs,flag.mjs,single.mjs,thermal.py,methods.json} active/a/{lead,lead2}/{net.bin,flag.bin,tuned.onnx} active/b/{audit,audit2}/{net.bin,tuned.onnx} suffice/scope/{net.bin,flag.bin,tuned.onnx} revision/{cuts.json,intent/net.bin,intent/flag.bin,intent/tuned.onnx} whole/full/{tuned.onnx,net.bin} rank/{engine.mjs,locked.json} rethink/{verifier.mjs,resolve/tuned.onnx,resolve/net.bin} candidate/{words.mjs,names.json,fields.json} selective/{initial.json,encoder.mjs} vocab.txt >active/assets.sha256
shasum -a256 active/{protocol.md,prepare.py,pairs.txt,singles.txt,propose.mjs,assets.sha256} active/{a,b}/{train.py,train.json,tokenize.mjs,spark.sh,export.py,spark.sha256} >active/frozen.sha256
date -u >active/time.txt
