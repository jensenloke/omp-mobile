set -eo pipefail
test -s pairguard/b/train.json
node pairguard/b/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C pairguard/b train.py train.json ids.json names.json | ssh dgx-spark 'mkdir -p ~/omp-pairguard-v1 && cd ~/omp-pairguard-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-pairguard-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-active-b-v1:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee pairguard/b/train.log
ssh dgx-spark 'cd ~/omp-pairguard-v1 && tar cf - */{run.json,net.bin,encoder.safetensors}'|tar xf - -C pairguard/b
for k in control guard guard2;do .venv/bin/python -W ignore pairguard/b/export.py "$k";done
