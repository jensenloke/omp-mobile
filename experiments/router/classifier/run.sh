#!/bin/bash
set -eo pipefail
shasum -a 256 -c classifier/frozen.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - classifier/{mini,tfidf}.{json,bin} classifier/{cal,test}.json classifier/{phone,model,encoder}.mjs classifier/frozen.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c classifier/frozen.sha256 && termux-battery-status|grep temperature'
ssh oppo-find-n5 'cd ~/router-lab-v1 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node classifier/phone.mjs'
ssh oppo-find-n5 'cat ~/router-lab-v1/classifier/phone.json' >classifier/phone.json
