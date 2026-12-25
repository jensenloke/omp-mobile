set -eo pipefail
shasum -a256 -c cancel/{assets,frozen,blind}.sha256 >/dev/null
shasum -a256 cancel/inputs.json >cancel/input.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - cancel/{inputs.json,input.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=40 -o ServerAliveCountMax=8 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c cancel/assets.sha256 cancel/input.sha256 && python cancel/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node cancel/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum cancel/{scores,speed}.json >cancel/receipt.sha256 && tar cf - cancel/{receipt.sha256,scores.json,speed.json,thermal.jsonl}'|tar xf -
shasum -a256 -c cancel/receipt.sha256
