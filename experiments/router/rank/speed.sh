set -eo pipefail
while ! grep -q 'saved older4' rank/test.log; do sleep 5;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - rank/speed.mjs |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python rank/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node rank/speed.mjs && cat rank/speed.json' >rank/speed.json
