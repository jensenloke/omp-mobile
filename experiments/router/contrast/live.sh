#!/bin/bash
set -eo pipefail
ssh oppo-find-n5 'cd ~/router-lab-v1 && cat >contrast/live.mjs && sha256sum -c contrast/frozen.sha256 >/dev/null && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node contrast/live.mjs' < contrast/live.mjs
ssh oppo-find-n5 'cat ~/router-lab-v1/contrast/live.json' > contrast/live.json
