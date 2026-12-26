# Reacquire a temporary lock only during active blocks. Respect cooling and the charge floor.
set -eu
cd "$HOME/router-lab-v1"
runner="$1"
name="$2"
until ! kill -0 "$runner" 2>/dev/null || test -e "scale/$name.done" || test "$SECONDS" -ge 32400; do
  if test -e "scale/$name.cool";then sleep 25;continue;fi
  bash scale/awake.sh "$runner" "$name"
  sleep 20
done
