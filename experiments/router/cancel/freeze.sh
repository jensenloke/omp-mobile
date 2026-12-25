set -eo pipefail
ssh dgx-spark 'cd ~/omp-cancel-v1; sha256sum */{net.bin,run.json,encoder.safetensors}; cd ~/omp-candidate-v1; sha256sum {cross,cross2}/{net.bin,encoder.safetensors}' >cancel/spark.sha256
head -6 cancel/spark.sha256 | (cd cancel && shasum -a256 -c -)
tail -4 cancel/spark.sha256 | (cd candidate && shasum -a256 -c -)
shasum -a256 cancel/{run.mjs,verifier.mjs,thermal.py,gate.json} cancel/{revised,revised2}/{net.bin,tuned.onnx} candidate/{cross,cross2}/{net.bin,tuned.onnx} candidate/{words.mjs,names.json,fields.json} rank/{engine.mjs,ranker/net.bin,ranker/tuned.onnx,locked.json} cascade/gate.json selective/{encoder.mjs,initial.json} vocab.txt >cancel/assets.sha256
shasum -a256 cancel/{protocol.md,fit.py,train.py,prepare.py,tokenize.mjs,train.json,embed.mjs,lessons.txt,single.txt,assets.sha256,spark.sha256,export.py,spark.sh} >cancel/frozen.sha256
date -u >cancel/time.txt
COPYFILE_DISABLE=1 tar --no-xattrs -cf - cancel/{run.mjs,verifier.mjs,thermal.py,gate.json,assets.sha256} cancel/{revised,revised2}/{net.bin,tuned.onnx}|ssh -o ServerAliveInterval=30 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c cancel/assets.sha256'
