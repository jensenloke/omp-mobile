set -eo pipefail
COPYFILE_DISABLE=1 tar --no-xattrs -cf - src runtime bin package.json experiments/router/choice/{bench.mjs,block.sh,dev.mjs,words.mjs,native.mjs,examples.mjs,shown.mjs} |ssh oppo-find-n5 'umask 077;mkdir -p ~/router-lab-v1/choice/app && cd ~/router-lab-v1/choice/app && tar xf -'
