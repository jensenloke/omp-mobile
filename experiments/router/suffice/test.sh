set -eo pipefail
shasum -a256 -c suffice/{assets,frozen,blind}.sha256 >/dev/null
shasum -a256 suffice/inputs.json >suffice/input.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - suffice/{inputs.json,input.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=40 -o ServerAliveCountMax=8 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c suffice/assets.sha256 suffice/input.sha256 && python suffice/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node suffice/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum suffice/{scores,speed}.json >suffice/receipt.sha256 && tar cf - suffice/{receipt.sha256,scores.json,speed.json,thermal.jsonl}'|tar xf -
shasum -a256 -c suffice/receipt.sha256
