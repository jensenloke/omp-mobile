#!/bin/bash
set -eo pipefail
for name in "$@"; do
 ssh dgx-spark "cd ~/omp-risk-v1 && tar cf - $name/encoder.safetensors"|tar xf - -C selective
done
