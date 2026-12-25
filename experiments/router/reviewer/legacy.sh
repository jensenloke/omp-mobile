set -eo pipefail
shasum -a256 reviewer/{legacy.mjs,inputs.json} router.mjs power.mjs baseline/{verified-read,recovery}.js classifier/{model.mjs,tfidf.json,tfidf.bin} policy/gate.mjs >reviewer/legacy.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - reviewer/{legacy.mjs,legacy.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c reviewer/legacy.sha256 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node reviewer/legacy.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum reviewer/legacy.json >reviewer/extra-receipt.sha256 && tar cf - reviewer/{legacy.json,extra-receipt.sha256}'|tar xf -
shasum -a256 -c reviewer/extra-receipt.sha256
