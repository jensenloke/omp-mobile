set -eo pipefail
shasum -a256 revision/{legacy.mjs,inputs.json} router.mjs power.mjs baseline/{verified-read,recovery}.js classifier/{model.mjs,tfidf.json,tfidf.bin} policy/gate.mjs >revision/legacy.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - revision/{legacy.mjs,legacy.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c revision/legacy.sha256 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node revision/legacy.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum revision/legacy.json >revision/extra-receipt.sha256 && tar cf - revision/{legacy.json,extra-receipt.sha256}'|tar xf -
shasum -a256 -c revision/extra-receipt.sha256
