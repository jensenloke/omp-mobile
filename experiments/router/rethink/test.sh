set -eo pipefail
shasum -a256 -c rethink/{assets,frozen,blind}.sha256 >/dev/null
shasum -a256 rethink/inputs.json >rethink/input.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - rethink/{inputs.json,input.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=40 -o ServerAliveCountMax=8 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c rethink/assets.sha256 rethink/input.sha256 && python rethink/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node rethink/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum rethink/{scores,speed}.json >rethink/receipt.sha256 && tar cf - rethink/{receipt.sha256,scores.json,speed.json,thermal.jsonl}'|tar xf -
shasum -a256 -c rethink/receipt.sha256
