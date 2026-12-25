set -eo pipefail
while ! grep -q 'saved older4' candidate/test.log; do sleep 5;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - candidate/speed.mjs |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python candidate/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node candidate/speed.mjs && cat candidate/speed.json' >candidate/speed.json
