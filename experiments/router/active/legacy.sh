set -eo pipefail
shasum -a256 active/{legacy.mjs,inputs.json} router.mjs power.mjs baseline/{verified-read,recovery}.js classifier/{model.mjs,tfidf.json,tfidf.bin} policy/gate.mjs >active/legacy.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - active/{legacy.mjs,legacy.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c active/legacy.sha256 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node active/legacy.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum active/legacy.json >active/extra-receipt.sha256 && tar cf - active/{legacy.json,extra-receipt.sha256}'|tar xf -
shasum -a256 -c active/extra-receipt.sha256
