set -eo pipefail
source candidate/usb.sh
until [ -s candidate/replay.json ];do sleep 4;done
COPYFILE_DISABLE=1 tar --no-xattrs -cf - candidate/fieldsRun.mjs|ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum -c candidate/phone.sha256 >/dev/null && python candidate/gate.py && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node candidate/fieldsRun.mjs fields test'
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - candidate/{fieldsResult.json,thermal.jsonl}'|tar xf -
