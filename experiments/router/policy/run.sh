#!/bin/bash
set -eo pipefail
shasum -a 256 -c policy/frozen.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - policy/*.mjs policy/{new,previous,spec}.json policy/frozen.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c policy/frozen.sha256'
for task in bench live; do
 ssh oppo-find-n5 "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node policy/$task.mjs"
 file=results
 if [ "$task" = live ]; then file=live; fi
 ssh oppo-find-n5 "cat ~/router-lab-v1/policy/$file.json" > policy/$file.json
done
