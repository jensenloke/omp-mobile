#!/bin/bash
set -eo pipefail
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C contrast triples.json initial.bin -C ../selective divtrain.py diverse.json ids.json labels.json hard.json initial.json |ssh dgx-spark 'cd ~/omp-risk-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-risk-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1:/omp-contrast-v1:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u divtrain.py' |tee selective/divtrain.log
ssh dgx-spark 'cd ~/omp-risk-v1 && tar cf - */{run.json,net.bin,logits.npy,after.npy}'|tar xf - -C selective
