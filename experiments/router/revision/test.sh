set -eo pipefail
shasum -a256 -c revision/{assets,frozen,blind}.sha256 >/dev/null
shasum -a256 revision/inputs.json >revision/input.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - revision/{inputs.json,input.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=40 -o ServerAliveCountMax=8 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c revision/assets.sha256 revision/input.sha256 && python revision/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node revision/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum revision/{scores,speed}.json >revision/receipt.sha256 && tar cf - revision/{receipt.sha256,scores.json,speed.json,thermal.jsonl}'|tar xf -
shasum -a256 -c revision/receipt.sha256
