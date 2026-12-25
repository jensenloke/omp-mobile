#!/bin/bash
set -eo pipefail
shasum -a 256 -c contrast/frozen.sha256 >/dev/null
COPYFILE_DISABLE=1 tar --no-xattrs -cf - contrast/*.mjs contrast/{previous,test}.json contrast/frozen.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c contrast/frozen.sha256 >/dev/null'
ssh oppo-find-n5 'cd ~/router-lab-v1 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node contrast/bench.mjs'
ssh oppo-find-n5 'cat ~/router-lab-v1/contrast/results.json' > contrast/results.json
