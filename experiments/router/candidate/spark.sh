set -eo pipefail
python3 candidate/prepare.py
node candidate/tokenize.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C candidate train.py train.json ids.json names.json | ssh dgx-spark 'mkdir -p ~/omp-candidate-v1 && cd ~/omp-candidate-v1 && tar xf -'
ssh dgx-spark 'cd ~/omp-candidate-v1 && docker run --rm --network none --gpus all --memory=3400m --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/lab" -v "$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py' |tee candidate/train.log
ssh dgx-spark 'cd ~/omp-candidate-v1 && tar cf - */{run.json,net.bin,encoder.safetensors}'|tar xf - -C candidate
for k in cross jointrole cross2 jointrole2;do .venv/bin/python -W ignore candidate/export.py "$k";done
