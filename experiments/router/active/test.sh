set -eo pipefail
shasum -a256 -c active/{assets,frozen,blind}.sha256 >/dev/null
shasum -a256 active/inputs.json >active/input.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - active/{inputs.json,input.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=40 -o ServerAliveCountMax=8 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c active/assets.sha256 active/input.sha256 && python active/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node active/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum active/{scores,speed}.json >active/receipt.sha256 && tar cf - active/{receipt.sha256,scores.json,speed.json,thermal.jsonl}'|tar xf -
shasum -a256 -c active/receipt.sha256
