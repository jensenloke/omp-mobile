#!/bin/bash
set -eo pipefail
ssh oppo-find-n5 'cd ~/router-lab-v1 && cat >abstain/live.mjs && sha256sum -c abstain/frozen.sha256 >/dev/null && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node abstain/live.mjs' < abstain/live.mjs
ssh oppo-find-n5 'cat ~/router-lab-v1/abstain/live.json' > abstain/live.json
