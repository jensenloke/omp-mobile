set -eo pipefail
source candidate/usb.sh
until [ -s candidate/speed.json ];do sleep 4;done
sed -e 's/,roles=\[\]/,vectors=[],roles=[]/' -e 's/const norm=Math.hypot(...v)/const norm=Math.hypot(...v);vectors.push(v.map(x=>x\/norm))/' -e 's/base:b,roles/base:b,vectors,roles/' candidate/engine.mjs >candidate/instrumented.mjs
COPYFILE_DISABLE=1 tar --no-xattrs -cf - candidate/{instrumented,replay}.mjs | ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python candidate/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node candidate/replay.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - candidate/{cross,cross2,jointrole,jointrole2}/phone.bin'|tar xf -
.venv/bin/python candidate/replay.py
