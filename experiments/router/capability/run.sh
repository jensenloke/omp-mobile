#!/bin/bash
set -eo pipefail
shasum -a 256 -c capability/frozen.sha256 >/dev/null
COPYFILE_DISABLE=1 tar --no-xattrs -cf - capability/*.mjs capability/{train,test,previous,cal,expected,head}.json capability/head.bin capability/frozen.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c capability/frozen.sha256 >/dev/null'
for task in check bench; do
 ssh oppo-find-n5 "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node capability/$task.mjs"
done
ssh oppo-find-n5 'cat ~/router-lab-v1/capability/results.json' > capability/results.json
