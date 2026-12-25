set -eo pipefail
while ! grep -q 'saved older4' span/test.log; do sleep 5;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - span/speed.mjs |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python span/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node span/speed.mjs && cat span/speed.json' >span/speed.json
