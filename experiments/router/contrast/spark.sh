#!/bin/bash
set -eo pipefail
cd contrast
COPYFILE_DISABLE=1 tar --no-xattrs -cf - train.py ids.json triples.json labels.json initial.bin initial.json | ssh dgx-spark 'cd ~/omp-contrast-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-contrast-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee train.log
ssh dgx-spark 'cd ~/omp-contrast-v1 && tar cf - run.json before.npy after.npy net.bin encoder.safetensors'|tar xf -
