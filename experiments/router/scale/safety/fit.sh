#!/bin/bash
# Run from private lab root. Uses the same frozen train, dev and primary predictions.
set -euo pipefail
umask 077
: "${SPARK_HOST:?Set SPARK_HOST to the training host}"
cd scale
remote=$(ssh "$SPARK_HOST" 'umask 077;mktemp -d "$HOME/omp-scale-veto.XXXXXXXX"')
echo "$remote" >safety/remote.log
(cd model;COPYFILE_DISABLE=1 tar --no-xattrs -cf - train.json dev.json train.f32 dev.f32 labels.json seed226/parity.f32) |ssh "$SPARK_HOST" "cd '$remote' && tar xf -"
cd safety
scp -q fit.py grams.py "$SPARK_HOST:$remote/"
for task in fit grams; do
ssh "$SPARK_HOST" "cd '$remote' && docker run --rm --network none --cpus=2 --memory=1600m --user \"\$(id -u):\$(id -g)\" -e HOME=/tmp -e OPENBLAS_NUM_THREADS=2 -e OMP_NUM_THREADS=2 -v \"\$PWD:/lab\" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u $task.py" |tee "$task.log"
done
ssh "$SPARK_HOST" "cd '$remote' && sha256sum gate.bin parity.f32 veto.json grams.bin gramparity.f32 grams.json fit.py grams.py >veto.sha256 && tar cf - gate.bin parity.f32 veto.json grams.bin gramparity.f32 grams.json veto.sha256" |tar xf -
shasum -a256 -c veto.sha256
