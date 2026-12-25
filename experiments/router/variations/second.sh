set -eo pipefail
while [ ! -e variations/done.flag ];do sleep 3;done
bash selective/sync.sh variations/{single.mjs,single.json}
for k in div4 cost4;do
 python3 variations/monitor.py gate
 bash selective/usb.sh "cd ~/router-lab-v1 && proot-distro login debian --bind \"\$PWD:/lab\" --work-dir /lab -- node variations/single.mjs $k test"
 bash selective/usb.sh "cat ~/router-lab-v1/variations/single-$k.json" >variations/single-$k.json
done
