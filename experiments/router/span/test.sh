set -eo pipefail
shasum -a256 -c span/{frozen,blind}.sha256 >/dev/null
head -39 selective/frozen.sha256 |grep -vF -e '/cal.json' -e '/train.json' >span/phone.sha256
shasum -a256 span/{inputs.json,locked.json,encoder.mjs,core.mjs,engine.mjs,older.mjs,phone.sh,gate.py} span/{tagged,controlspan,tagged2,controlspan2}/{tag.bin,net.bin,tuned.onnx} reversal/{swaploss,swapce,loss2,ce2}/{net.bin,tuned.onnx} balanced/{focus,pairs,fields,seed2}/{net.bin,tuned.onnx} transfer/{simple,repeat,expanded,replicate}/{net.bin,tuned.onnx} selective/{initial.json,encoder.mjs} selective/{plain,div4,div12,divce,cost4}/{net.bin,tuned.onnx} vocab.txt model_qint8_arm64.onnx >>span/phone.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - span/{inputs.json,phone.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf -'
ssh -o ServerAliveInterval=12 oppo-find-n5 'bash ~/router-lab-v1/span/phone.sh' |tee span/test.log
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - span/{tagged,controlspan,tagged2,controlspan2,swaploss,swapce,loss2,ce2,focus,pairs,fields,seed2,prior,contrast,plain,fixed,cost4,div4,divce,div12,expanded,repeat,replicate,simple,older0,older1,older2,older3,older4}.json span/{thermal.jsonl,checked.txt}'|tar xf -
