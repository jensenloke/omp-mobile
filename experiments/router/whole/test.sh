set -eo pipefail
shasum -a256 -c whole/{assets,frozen,blind}.sha256 >/dev/null
shasum -a256 whole/inputs.json whole/probes.json >whole/input.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - whole/{inputs.json,probes.json,input.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=40 -o ServerAliveCountMax=8 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c whole/assets.sha256 whole/input.sha256 && python whole/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node whole/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum whole/{scores,speed}.json >whole/receipt.sha256 && tar cf - whole/{receipt.sha256,scores.json,speed.json,thermal.jsonl}'|tar xf -
shasum -a256 -c whole/receipt.sha256
