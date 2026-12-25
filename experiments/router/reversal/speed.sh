set -eo pipefail
while ! grep -q 'saved older4' reversal/test.log; do sleep 5;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - reversal/speed.mjs |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && python reversal/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node reversal/speed.mjs && cat reversal/speed.json' >reversal/speed.json
