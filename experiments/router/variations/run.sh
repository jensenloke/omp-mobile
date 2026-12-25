set -eo pipefail
shasum -a256 -c selective/frozen.sha256 variations/lock.sha256 >/dev/null
bash selective/sync.sh variations/{inputs.json,core.mjs,older.mjs}
shasum -a256 variations/{inputs.json,core.mjs,older.mjs} selective/{engine.mjs,encoder.mjs,locked.json,initial.json} selective/{cost4,div4,div12,divce,plain}/{tuned.onnx,net.bin} contrast/{tuned.onnx,control.bin,net.bin} abstain/net.bin model_qint8_arm64.onnx vocab.txt | bash selective/usb.sh 'cd ~/router-lab-v1 && sha256sum -c -' >/dev/null
for k in cost4 prior div4 contrast fixed plain divce div12 older0 older1 older2 older3 older4; do
 if [ -s variations/$k.json ];then continue;fi
 python3 variations/monitor.py gate
 case "$k" in
  older*) args="older.mjs ${k#older}";;
  *) args="core.mjs $k test";;
 esac
 bash selective/usb.sh "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node variations/$args"
 bash selective/usb.sh "cat ~/router-lab-v1/variations/$k.json" >variations/$k.part
 python3 -c "import json;v=json.load(open('variations/$k.part'));assert len(v if isinstance(v,list) else v['rows'])==len(json.load(open('variations/inputs.json')))"
 mv variations/$k.part variations/$k.json
 echo "saved $k"
done
touch variations/done.flag
