set -eo pipefail
cd "$(dirname "$0")/../../.."
lab=${OMP_ROUTER_DIR:?}
(cd "$lab";shasum -a256 -c live/frozen.sha256)
ssh oppo-find-n5 'test ! -e ~/router-lab-v1/live/results.jsonl' || { echo "Existing evidence or no connection. Use a fresh lab for another run." >&2;exit 1; }
bash experiments/router/live/upload.sh
COPYFILE_DISABLE=1 tar --no-xattrs -C "$lab" -cf - live/inputs.json live/inputs.sha256 |ssh oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c live/inputs.sha256'
for i in 0 1 2 3 4 5;do
 echo "Block $i $(date -u)"
 ssh -o ServerAliveInterval=25 -o ServerAliveCountMax=8 oppo-find-n5 "bash ~/router-lab-v1/live/app/experiments/router/live/block.sh $i"
done
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum live/results.jsonl >live/results.sha256 && tar cf - live/results.jsonl live/results.sha256'|tar -C "$lab" -xf -
(cd "$lab";shasum -a256 -c live/results.sha256)
