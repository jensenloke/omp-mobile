set -eo pipefail
python3 cancel/prepare.py
node cancel/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C cancel train.py train.json ids.json names.json | ssh dgx-spark 'mkdir -p ~/omp-cancel-v1 && cd ~/omp-cancel-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-cancel-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-candidate-v1:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee cancel/train.log
ssh dgx-spark 'cd ~/omp-cancel-v1 && tar cf - */{run.json,net.bin,encoder.safetensors}'|tar xf - -C cancel
for k in revised revised2;do .venv/bin/python -W ignore cancel/export.py "$k";done
