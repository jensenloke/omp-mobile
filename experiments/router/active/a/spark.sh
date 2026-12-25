set -eo pipefail
node active/a/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C active/a train.py train.json ids.json labels.json | ssh dgx-spark 'mkdir -p ~/omp-active-a-v1 && cd ~/omp-active-a-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-active-a-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-suffice-v1/scope:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee active/a/train.log
ssh dgx-spark 'cd ~/omp-active-a-v1 && tar cf - */{run.json,net.bin,flag.bin} lead*/encoder.safetensors'|tar xf - -C active/a
for k in lead lead2;do .venv/bin/python -W ignore active/a/export.py "$k";done
