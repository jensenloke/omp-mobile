set -eo pipefail
cd "${OMP_ROUTER_DIR:?}"
ssh oppo-find-n5 'cd ~/router-lab-v1 && tar cf - choice/server-[0-5]*.log' | tar xf -
