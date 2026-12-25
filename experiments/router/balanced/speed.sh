set -eo pipefail
while ! grep -q 'saved older4' balanced/test.log; do sleep 5;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - balanced/speed.mjs |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python balanced/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node balanced/speed.mjs && cat balanced/speed.json' >balanced/speed.json
