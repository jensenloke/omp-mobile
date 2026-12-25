set -eo pipefail
shasum -a256 -c transfer/{frozen,blind}.sha256 >/dev/null
head -39 selective/frozen.sha256 |grep -vF -e '/cal.json' -e '/train.json' >transfer/phone.sha256
shasum -a256 transfer/{inputs.json,locked.json,core.mjs,engine.mjs,older.mjs,phone.sh,gate.py} transfer/{simple,repeat,expanded,replicate}/{net.bin,tuned.onnx} selective/{initial.json,encoder.mjs} selective/{plain,div4,div12,divce,cost4}/{net.bin,tuned.onnx} vocab.txt model_qint8_arm64.onnx >>transfer/phone.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - transfer/{inputs.json,phone.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=12 oppo-find-n5 'bash ~/router-lab-v1/transfer/phone.sh' |tee transfer/test.log
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - transfer/{prior,contrast,plain,fixed,cost4,div4,divce,div12,expanded,repeat,replicate,simple,older0,older1,older2,older3,older4}.json transfer/{thermal.jsonl,checked.txt}'|tar xf -
