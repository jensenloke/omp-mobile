#!/bin/bash
set -eo pipefail
ssh oppo-find-n5 'cd ~/router-lab-v1 && cat >capability/live.mjs && sha256sum -c capability/frozen.sha256 >/dev/null && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node capability/live.mjs' < capability/live.mjs
ssh oppo-find-n5 'cat ~/router-lab-v1/capability/live.json' > capability/live.json
