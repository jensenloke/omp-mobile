#!/bin/bash
set -eo pipefail
shasum -a 256 -c multitask/frozen.sha256 >/dev/null
COPYFILE_DISABLE=1 tar --no-xattrs -cf - multitask/*.mjs multitask/{train,test,previous,cal,expected,net}.json multitask/net.bin multitask/frozen.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c multitask/frozen.sha256 >/dev/null'
for task in check bench; do
 ssh oppo-find-n5 "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node multitask/$task.mjs"
done
ssh oppo-find-n5 'cat ~/router-lab-v1/multitask/results.json' > multitask/results.json
