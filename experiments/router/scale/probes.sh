# Secondary run. The seven-way phone runner and the original files are never modified.
set -eu
cd "$HOME/router-lab-v1"
test -f scale/live.done
test -f "scale/$1-jobs.json"
case "$1" in dev|confirm) ;; *) exit 2;; esac
umask 077
mkdir scale/probe.lock
trap 'mv scale/probe.lock "scale/probe.lock.$(date +%s)"' EXIT
echo "$1" >scale/probe-split
base=scale/app/experiments/router/scale
sed 's/block.sh bench/block.sh probe/' "$base/loop.sh" >"scale/$1-loop.sh"
bash "scale/$1-loop.sh" "$1" &
runner=$!
bash scale/supervise.sh "$runner" "$1" &
wait "$runner"
