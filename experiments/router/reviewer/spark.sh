set -eo pipefail
test -s reviewer/train.json
node reviewer/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C reviewer train.py train.json ids.json names.json | ssh dgx-spark 'mkdir -p ~/omp-reviewer-v1 && cd ~/omp-reviewer-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-reviewer-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-rethink-v1:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee reviewer/train.log
ssh dgx-spark 'cd ~/omp-reviewer-v1 && tar cf - */{run.json,net.bin,encoder.safetensors}'|tar xf - -C reviewer
for k in judge judge2;do .venv/bin/python -W ignore reviewer/export.py "$k";done
