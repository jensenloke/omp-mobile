set -eo pipefail
test -s active/b/train.json
node active/b/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C active/b train.py train.json ids.json names.json | ssh dgx-spark 'mkdir -p ~/omp-active-b-v1 && cd ~/omp-active-b-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-active-b-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-whole-v1:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee active/b/train.log
ssh dgx-spark 'cd ~/omp-active-b-v1 && tar cf - */{run.json,net.bin,encoder.safetensors}'|tar xf - -C active/b
for k in audit audit2;do .venv/bin/python -W ignore active/b/export.py "$k";done
