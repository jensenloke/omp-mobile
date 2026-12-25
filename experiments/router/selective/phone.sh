#!/bin/bash
set -eo pipefail
phase=$1
shift
for k in "$@"; do
 bash selective/usb.sh "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node selective/device.mjs $k $phase"
 ext=".json"; if [ "$phase" = dev ]; then ext=".*"; fi
 bash selective/usb.sh "cd ~/router-lab-v1 && tar cf - selective/$k-$phase$ext" |tar xf -
done
