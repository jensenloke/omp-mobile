set -eo pipefail
python3 transfer/stress.py
shasum -a256 transfer/{stress.json,stressInputs.json,stress.mjs} >transfer/stress.sha256
while ! grep -q 'saved older4' transfer/test.log;do sleep 3;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - transfer/{stressInputs.json,stress.mjs}|ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'set -e; cd ~/router-lab-v1; for k in div4 expanded simple repeat replicate cost4; do python transfer/gate.py; proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node transfer/stress.mjs "$k" test;done'
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - transfer/stress-*.json transfer/thermal.jsonl' |tar xf -
