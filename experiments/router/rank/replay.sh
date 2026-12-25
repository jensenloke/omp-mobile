set -eo pipefail
source rank/usb.sh
while ! test -s rank/speed.json;do sleep 4;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - rank/replay.mjs|ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python rank/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node rank/replay.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - rank/{ranker,ranker2,nonece,nonece2}/phone.bin'|tar xf -
.venv/bin/python rank/replay.py
