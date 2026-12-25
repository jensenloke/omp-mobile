#!/bin/bash
set -eo pipefail
cd contrast
sed -e "s/v.cuda().requires_grad_(k.startswith('encoder.'))/v.cuda()/" -e 's/assert min(delta)>0/assert max(delta)==0/' -e '/^ save_file/d' -e 's/after.npy/control.npy/g;s/net.bin/control.bin/g;s/run.json/control-run.json/g;s/before.npy/control-before.npy/g' train.py > control.py
ssh dgx-spark 'cd ~/omp-contrast-v1 && cat >control.py && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u control.py' < control.py |tee control.log
ssh dgx-spark 'cd ~/omp-contrast-v1 && tar cf - control-run.json control.bin'|tar xf -
