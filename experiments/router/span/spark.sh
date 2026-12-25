set -eo pipefail
python3 span/prepare.py
node span/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C contrast initial.bin -C ../selective diverse.json initial.json -C ../span train.py ids.json labels.json tags.json | ssh dgx-spark 'mkdir -p ~/omp-span-v1 && cd ~/omp-span-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-span-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee span/train.log
ssh dgx-spark 'cd ~/omp-span-v1 && tar cf - */{run.json,net.bin,tag.bin,logits.npy,after.npy,encoder.safetensors}'|tar xf - -C span
for k in tagged controlspan tagged2 controlspan2;do .venv/bin/python -W ignore span/export.py "$k";done
