set -eo pipefail
cd "$(dirname "$0")/../../.."
lab=${OMP_ROUTER_DIR:?}
(cd "$lab";shasum -a256 -c choice/frozen.sha256)
ssh oppo-find-n5 'test ! -e ~/router-lab-v1/choice/results.jsonl' || { echo "Existing evidence or no connection. Use a fresh lab for another run." >&2;exit 1; }
bash experiments/router/choice/upload.sh
COPYFILE_DISABLE=1 tar --no-xattrs -C "$lab" -cf - choice/inputs.json choice/inputs.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c choice/inputs.sha256'
bash experiments/router/choice/resume.sh
