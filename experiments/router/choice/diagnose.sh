set -eo pipefail
for method in "$@";do
 case "$method" in words|native|dev|examples|shown) ;; *)exit 2;; esac
 while true;do
  info=$(ssh -o ConnectTimeout=12 oppo-find-n5 'termux-battery-status'|python3 -c 'import sys,json;b=json.load(sys.stdin);print(b["temperature"],b["percentage"])')
  read -r t b <<< "$info"
  echo "$method C $t charge $b"
  if ((b<=20));then exit 2;fi
  if python3 -c 'import sys;sys.exit(not 0<float(sys.argv[1])<37.5)' "$t";then break;fi
  sleep 45
 done
 ssh -o ServerAliveInterval=25 oppo-find-n5 "cd ~/router-lab-v1/choice; bash app/experiments/router/choice/block.sh $method $method"
done
