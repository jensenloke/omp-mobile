set -eo pipefail
while ! test -s span/speed.json;do sleep 3;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - span/trace.mjs |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python span/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node span/trace.mjs phone && tar cf - span/{tagged,tagged2,controlspan,controlspan2}/phone.bin'|tar xf -
.venv/bin/python -W ignore span/tracecheck.py
