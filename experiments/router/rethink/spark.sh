set -eo pipefail
python3 rethink/prepare.py
node rethink/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C rethink train.py train.json ids.json names.json | ssh dgx-spark 'mkdir -p ~/omp-rethink-v1 && cd ~/omp-rethink-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-rethink-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-cancel-v1:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee rethink/train.log
ssh dgx-spark 'cd ~/omp-rethink-v1 && tar cf - */{run.json,net.bin,encoder.safetensors}'|tar xf - -C rethink
for k in resolve resolve2;do .venv/bin/python -W ignore rethink/export.py "$k";done
