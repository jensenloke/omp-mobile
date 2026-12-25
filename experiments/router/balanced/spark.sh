set -eo pipefail
python3 balanced/prepare.py
node balanced/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C contrast initial.bin -C ../selective diverse.json initial.json -C ../balanced train.py ids.json labels.json | ssh dgx-spark 'mkdir -p ~/omp-balanced-v1 && cd ~/omp-balanced-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-balanced-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee balanced/train.log
ssh dgx-spark 'cd ~/omp-balanced-v1 && tar cf - */{run.json,net.bin,logits.npy,after.npy,encoder.safetensors}'|tar xf - -C balanced
for k in focus pairs fields seed2;do .venv/bin/python -W ignore balanced/export.py "$k";done
