set -eo pipefail
shasum -a256 rethink/{legacy.mjs,inputs.json} router.mjs power.mjs baseline/{verified-read,recovery}.js classifier/{model.mjs,tfidf.json,tfidf.bin} policy/gate.mjs >rethink/legacy.sha256
COPYFILE_DISABLE=1 tar --no-xattrs -cf - rethink/{legacy.mjs,legacy.sha256} |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c rethink/legacy.sha256 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node rethink/legacy.mjs'
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum rethink/legacy.json >rethink/extra-receipt.sha256 && tar cf - rethink/{legacy.json,extra-receipt.sha256}'|tar xf -
shasum -a256 -c rethink/extra-receipt.sha256
