set -eo pipefail
python3 rank/prepare.py
node rank/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C contrast initial.bin -C ../selective diverse.json initial.json -C ../rank train.py ids.json labels.json | ssh dgx-spark 'mkdir -p ~/omp-rank-v1 && cd ~/omp-rank-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-rank-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee rank/train.log
ssh dgx-spark 'cd ~/omp-rank-v1 && tar cf - */{run.json,net.bin,logits.npy,after.npy,encoder.safetensors}'|tar xf - -C rank
for k in ranker nonece ranker2 nonece2;do .venv/bin/python -W ignore rank/export.py "$k";done
