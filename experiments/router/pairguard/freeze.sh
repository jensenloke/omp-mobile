set -eo pipefail
ssh dgx-spark 'cd ~/omp-pairguard-v1 && sha256sum */{net.bin,run.json,encoder.safetensors} train.py train.json ids.json names.json;cd ~/omp-active-b-v1;sha256sum audit/{net.bin,encoder.safetensors}' >pairguard/spark.sha256
test $(wc -l <pairguard/spark.sha256) -eq 15
head -13 pairguard/spark.sha256 | (cd pairguard/b;shasum -a256 -c -)
tail -2 pairguard/spark.sha256 | (cd active/b;shasum -a256 -c -)
shasum -a256 -c active/assets.sha256 >/dev/null
cat active/assets.sha256 >pairguard/assets.sha256
shasum -a256 pairguard/{run.mjs,single.mjs,thermal.py,methods.json} pairguard/b/{guard,guard2,control}/{net.bin,tuned.onnx} >>pairguard/assets.sha256
shasum -a256 pairguard/{protocol.md,prepare.py,train.txt,assets.sha256,spark.sha256,contrast.py,analyze.py,blind.py} pairguard/b/{train.py,train.json,tokenize.mjs,spark.sh,export.py} >pairguard/frozen.sha256
date -u >pairguard/time.txt
