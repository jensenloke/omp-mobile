set -eo pipefail
shasum -a256 suffice/{legacy.mjs,inputs.json} router.mjs power.mjs baseline/{verified-read,recovery}.js classifier/{model.mjs,tfidf.json,tfidf.bin} policy/gate.mjs >suffice/legacy.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - suffice/{legacy.mjs,legacy.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c suffice/legacy.sha256 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node suffice/legacy.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum suffice/legacy.json >suffice/extra-receipt.sha256 && tar cf - suffice/{legacy.json,extra-receipt.sha256}'|tar xf -
shasum -a256 -c suffice/extra-receipt.sha256
