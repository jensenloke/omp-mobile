set -eo pipefail
shasum -a 256 -c cascade/{frozen,blind}.sha256 >/dev/null
grep -v -e 'cascade/embed.mjs' -e 'cascade/fit.py' -e 'cascade/protocol.md' cascade/frozen.sha256 >cascade/phone.sha256
shasum -a 256 cascade/inputs.json >>cascade/phone.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - cascade/{inputs.json,gate.json,verifier.mjs,run.mjs,thermal.py,phone.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=15 oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c cascade/phone.sha256 && python cascade/thermal.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node cascade/run.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - cascade/{result.json,thermal.jsonl}'|tar xf -
