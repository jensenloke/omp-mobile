set -eo pipefail
shasum -a256 whole/{legacy.mjs,inputs.json} router.mjs power.mjs baseline/{verified-read,recovery}.js classifier/{model.mjs,tfidf.json,tfidf.bin} policy/gate.mjs >whole/legacy.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - whole/{legacy.mjs,legacy.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c whole/legacy.sha256 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node whole/legacy.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum whole/legacy.json >whole/extra-receipt.sha256 && tar cf - whole/{legacy.json,extra-receipt.sha256}'|tar xf -
shasum -a256 -c whole/extra-receipt.sha256
