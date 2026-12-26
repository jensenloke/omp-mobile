# Keep the CPU awake only while the benchmark is active, never while cooling.
set -eu
cd "$HOME/router-lab-v1"
active=0
release(){
 if test "$active" -eq 1;then termux-wake-unlock;active=0;date;fi
}
trap release EXIT
trap 'exit 0' TERM INT HUP
while kill -0 "$1" 2>/dev/null && ! test -f dispatch/live.done && test "$SECONDS" -lt 86400;do
 if test -f dispatch/live.cool; then release
 elif test "$active" -eq 0;then termux-wake-lock;active=1;date;fi
 sleep 10
done
