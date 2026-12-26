set -eo pipefail
COPYFILE_DISABLE=1 tar --no-xattrs -cf - src runtime bin package.json experiments/router/live/{bench.mjs,block.sh} |ssh oppo-find-n5 'umask 077;mkdir -p ~/router-lab-v1/live/app && cd ~/router-lab-v1/live/app && tar xf -'
