set -eo pipefail
test -s whole/train.json
node whole/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C whole train.py train.json ids.json names.json | ssh dgx-spark 'mkdir -p ~/omp-whole-v1 && cd ~/omp-whole-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-whole-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-reviewer-v1:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee whole/train.log
ssh dgx-spark 'cd ~/omp-whole-v1 && tar cf - */{run.json,net.bin,encoder.safetensors}'|tar xf - -C whole
for k in full full2;do .venv/bin/python -W ignore whole/export.py "$k";done
