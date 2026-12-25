#!/bin/bash
set -eo pipefail
shasum -a 256 -c abstain/frozen.sha256 >/dev/null
COPYFILE_DISABLE=1 tar --no-xattrs -cf - abstain/*.mjs abstain/{train,test,previous,cal,expected,net}.json abstain/net.bin abstain/frozen.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c abstain/frozen.sha256 >/dev/null'
for task in check bench; do
 ssh oppo-find-n5 "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node abstain/$task.mjs"
done
ssh oppo-find-n5 'cat ~/router-lab-v1/abstain/results.json' > abstain/results.json
