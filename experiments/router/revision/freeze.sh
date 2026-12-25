set -eo pipefail
ssh dgx-spark 'cd ~/omp-revision-v1; sha256sum */{net.bin,flag.bin,run.json} intent*/encoder.safetensors; cd ~/omp-rank-v1; sha256sum ranker/{net.bin,encoder.safetensors}' >revision/spark.sha256
test $(wc -l <revision/spark.sha256) -eq 13
head -11 revision/spark.sha256 |(cd revision && shasum -a256 -c -)
tail -2 revision/spark.sha256 |(cd rank && shasum -a256 -c -)
cmp revision/frozen/net.bin rank/ranker/net.bin
shasum -a256 revision/{run.mjs,engine.mjs,flag.mjs,thermal.py,cuts.json} revision/{intent,intent2}/{net.bin,flag.bin,tuned.onnx} revision/frozen/flag.bin rank/{engine.mjs,ranker/net.bin,ranker/tuned.onnx,locked.json} cancel/{verifier.mjs,gate.json,revised/tuned.onnx,revised/net.bin} cascade/gate.json candidate/{words.mjs,names.json,fields.json} selective/{initial.json,encoder.mjs} vocab.txt >revision/assets.sha256
shasum -a256 revision/{protocol.md,train.py,train.json,prepare.py,extra.txt,tokenize.mjs,spark.sh,export.py,calibrate.mjs,cuts.json,spark.sha256,assets.sha256} >revision/frozen.sha256
date -u >revision/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - revision/{run.mjs,engine.mjs,flag.mjs,thermal.py,cuts.json,assets.sha256} revision/{intent,intent2}/{net.bin,flag.bin,tuned.onnx} revision/frozen/flag.bin |ssh -o ServerAliveInterval=30 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c revision/assets.sha256'
