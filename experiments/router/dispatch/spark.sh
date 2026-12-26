#!/bin/bash
# Private lab root. Requires the pre-installed training image and MiniLM snapshot.
set -euo pipefail
umask 077
: "${SPARK_HOST:?set SPARK_HOST}"
node dispatch/tokenize.mjs
(
cd dispatch
remote=$(ssh "$SPARK_HOST" 'umask 077; mktemp -d "$HOME/omp-dispatch.XXXXXXXX"')
echo "$remote" >remote.log
shasum -a256 train.py tokens.json >inputs.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - train.py tokens.json inputs.sha256|ssh "$SPARK_HOST" "cd '$remote' && tar xf - && sha256sum -c inputs.sha256"
ssh "$SPARK_HOST" "cd '$remote' && echo '53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db  ../omp-contrast-v1/base.safetensors' |sha256sum -c - && docker run --rm --network none --gpus all --cpus=2 --memory=3200m --user \"\$(id -u):\$(id -g)\" -e HOME=/tmp -v \"\$PWD:/lab\" -v \"\$HOME/omp-contrast-v1/base.safetensors:/lab/base.safetensors:ro\" -w /lab --entrypoint python3 vllm/vllm-openai:qwen4 -u train.py" |tee train.log
ssh "$SPARK_HOST" "cd '$remote' && sha256sum s827/* s937/* >outputs.sha256 && tar cf - s827 s937 outputs.sha256"|tar xf -
shasum -a256 -c outputs.sha256
)
for seed in s827 s937;do .venv/bin/python -W ignore dispatch/export.py "$seed";done
