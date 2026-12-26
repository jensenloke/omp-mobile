#!/bin/bash
# Invoke from the private lab root with a fresh output directory.
set -euo pipefail
umask 077
: "${SPARK_HOST:?Set SPARK_HOST to a configured SSH alias for the training host}"
cd scale/model
remote=$(ssh -o BatchMode=yes "$SPARK_HOST" 'umask 077;mktemp -d "$HOME/omp-scale-model.XXXXXXXX"')
printf '%s\n' "$remote" >spark-path.log
shasum -a256 train.py train.json dev.json train.f32 dev.f32 labels.json >inputs.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - train.py train.json dev.json train.f32 dev.f32 labels.json inputs.sha256 |ssh -o BatchMode=yes "$SPARK_HOST" "cd '$remote' && tar xf - && sha256sum -c inputs.sha256"
ssh -o BatchMode=yes "$SPARK_HOST" "cd '$remote' && docker run --rm --network none --cpus=2 --memory=1600m --user \"\$(id -u):\$(id -g)\" -e HOME=/tmp -e OPENBLAS_NUM_THREADS=2 -e OMP_NUM_THREADS=2 -v \"\$PWD:/lab\" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py" | tee train.log
ssh -o BatchMode=yes "$SPARK_HOST" "cd '$remote' && sha256sum seed*/* >outputs.sha256 && tar cf - seed* outputs.sha256" |tar xf -
shasum -a256 -c outputs.sha256
