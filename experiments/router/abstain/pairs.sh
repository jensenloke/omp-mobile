#!/bin/bash
set -eo pipefail
tar --no-xattrs -cf - abstain/pairs.{json,mjs}|ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node abstain/pairs.mjs'
ssh oppo-find-n5 'cat ~/router-lab-v1/abstain/paired.json' >abstain/paired.json
