set -eo pipefail
python3 revision/prepare.py
node revision/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C revision train.py train.json ids.json labels.json | ssh dgx-spark 'mkdir -p ~/omp-revision-v1 && cd ~/omp-revision-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-revision-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -v "$HOME/omp-rank-v1/ranker:/prev:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee revision/train.log
ssh dgx-spark 'cd ~/omp-revision-v1 && tar cf - */{run.json,net.bin,flag.bin} intent*/encoder.safetensors'|tar xf - -C revision
for k in intent intent2;do .venv/bin/python -W ignore revision/export.py "$k";done
