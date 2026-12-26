set -eu
umask 077
cd "$HOME/router-lab-v1"
export SPLIT="${1:-live}"
case "$SPLIT" in live|confirm|dev) ;; *) exit 2;; esac
base=scale/$SPLIT
sha256sum -c scale/model/runtime.sha256
sha256sum -c "$base-jobs.sha256"
mkdir "$base.lock" || exit 1
trap 'mv "$base.lock" "$base.lock.$(date +%s)"' EXIT
miss=0
n=0
while ! test -f "$base.done"; do
  n=$((n+1))
  if test "$n" -gt 200 || test "$miss" -ge 3; then echo 'Stopped, inspect logs';exit 1;fi
  if test -f "$base.cool"; then
    until termux-battery-status | python -c 'import sys,json; b=json.load(sys.stdin); print("cooling",b["percentage"],b["temperature"]);sys.exit(0 if 0<b["temperature"]<37.5 and b["percentage"]>20 else 1)'; do sleep 90; done
    mv "$base.cool" "$base.cool.$(date +%s)"
  fi
  before=$(if test -f "$base-results.jsonl"; then wc -l < "$base-results.jsonl";else echo 0;fi)
  bash scale/app/experiments/router/scale/block.sh bench || echo "block ended with $?"
  after=$(if test -f "$base-results.jsonl"; then wc -l < "$base-results.jsonl";else echo 0;fi)
  if test "$before" = "$after" && ! test -f "$base.cool";then miss=$((miss+1));else miss=0;fi
  sleep 2
done
echo "Finished $SPLIT"
