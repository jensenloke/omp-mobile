set -eo pipefail
python3 suffice/prepare.py
node suffice/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C suffice train.py train.json ids.json labels.json | ssh dgx-spark 'mkdir -p ~/omp-suffice-v1 && cd ~/omp-suffice-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-suffice-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-revision-v1/intent:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee suffice/train.log
ssh dgx-spark 'cd ~/omp-suffice-v1 && tar cf - */{run.json,net.bin,flag.bin} scope*/encoder.safetensors'|tar xf - -C suffice
for k in scope scope2;do .venv/bin/python -W ignore suffice/export.py "$k";done
