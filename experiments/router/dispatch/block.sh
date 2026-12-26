set -eu
umask 077
cd "$HOME/router-lab-v1"
test "$(getprop ro.product.model)" = CPH2671
sha256sum -c dispatch/app/src/readings.sha256 >/dev/null
cd "$HOME/pr8oppo"
echo '81899204b659d337673286051385b2efac8a930abb4cd7f9a8e453d185d03017  combined/classes.dex' | sha256sum -c -
if curl -s --max-time 2 http://127.0.0.1:8765/ >/dev/null; then echo 'Port in use';exit 1;fi
log="$HOME/router-lab-v1/dispatch/$1-server-$(date +%s).log"
bash run combined >"$log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
sleep 3
kill -0 "$pid"
cd "$HOME/router-lab-v1"
proot-distro login debian --bind "$PWD:/lab" --bind "$HOME/pr8oppo/key:/probe-key" --work-dir /lab -- node dispatch/app/experiments/router/dispatch/"$1".mjs "$(basename "$log")" "$pid"
