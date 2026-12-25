#!/bin/bash
set -eo pipefail
ssh oppo-find-n5 'cd ~/router-lab-v1 && cat >multitask/live.mjs && sha256sum -c multitask/frozen.sha256 >/dev/null && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node multitask/live.mjs' < multitask/live.mjs
ssh oppo-find-n5 'cat ~/router-lab-v1/multitask/live.json' > multitask/live.json
