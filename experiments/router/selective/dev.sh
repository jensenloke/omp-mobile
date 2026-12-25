#!/bin/bash
set -eo pipefail
for k in cost4 div4 divce div12;do
 for n in {1..120};do
  if [ -s selective/$k/tuned.onnx ] && shasum -a256 selective/$k/{net.bin,tuned.onnx} | bash selective/usb.sh 'cd ~/router-lab-v1 && sha256sum -c -' 2>/dev/null; then break; fi
  sleep 3
 done
 bash selective/phone.sh dev $k
done
