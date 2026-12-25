set -eo pipefail
shasum -a256 -c reviewer/{assets,frozen,blind}.sha256 >/dev/null
shasum -a256 reviewer/inputs.json >reviewer/input.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - reviewer/{inputs.json,input.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=40 -o ServerAliveCountMax=8 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c reviewer/assets.sha256 reviewer/input.sha256 && python reviewer/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node reviewer/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum reviewer/{scores,speed}.json >reviewer/receipt.sha256 && tar cf - reviewer/{receipt.sha256,scores.json,speed.json,thermal.jsonl}'|tar xf -
shasum -a256 -c reviewer/receipt.sha256
