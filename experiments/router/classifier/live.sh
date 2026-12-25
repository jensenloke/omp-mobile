#!/bin/bash
set -eo pipefail
ssh oppo-find-n5 'cd ~/router-lab-v1 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- env LIVE=no node --experimental-default-type=module classifier/live.mjs'
