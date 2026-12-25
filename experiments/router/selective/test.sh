#!/bin/bash
set -eo pipefail
shasum -a256 -c selective/frozen.sha256 >/dev/null
bash selective/sync.sh selective/{testInputs.json,locked.json,older.mjs}
shasum -a 256 selective/{engine.mjs,device.mjs,older.mjs,encoder.mjs,locked.json,testInputs.json} selective/{cost4,div4,div12,divce,plain}/{tuned.onnx,net.bin} contrast/{tuned.onnx,control.bin,net.bin} abstain/net.bin model_qint8_arm64.onnx | bash selective/usb.sh 'cd ~/router-lab-v1 && sha256sum -c -' >/dev/null
for k in prior div12 fixed contrast div4 plain cost4 divce; do
 if [ ! -s selective/$k-test.json ];then
  python3 selective/monitor.py gate
  bash selective/phone.sh test "$k"
 fi
done
for n in 0 1 2 3 4; do
 if [ ! -s selective/older$n.json ];then
  python3 selective/monitor.py gate
  bash selective/usb.sh "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node selective/older.mjs $n"
  bash selective/usb.sh "cat ~/router-lab-v1/selective/older$n.json" >selective/older$n.json
 fi
done
touch selective/done.flag
