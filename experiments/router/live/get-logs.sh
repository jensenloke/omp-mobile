set -eo pipefail
cd "${OMP_ROUTER_DIR:?}"
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - live/server-[0-5]*.log' | tar xf -
