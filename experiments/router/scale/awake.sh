# Temporary CPU wake lock while a specific phone runner is active.
set -eu
cd "$HOME/router-lab-v1"
kill -0 "$1"
trap 'termux-wake-unlock; date' EXIT
date
termux-wake-lock
until ! kill -0 "$1" 2>/dev/null || test -e "scale/$2.done" || test -e "scale/$2.cool" || test "$SECONDS" -gt 28800; do sleep 15; done
