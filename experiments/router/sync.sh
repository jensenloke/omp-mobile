#!/bin/bash
set -eo pipefail
COPYFILE_DISABLE=1 tar --no-xattrs -cf - *.mjs cases.txt | ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
bash phone.sh
