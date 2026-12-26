# Resume this sealed pilot after the prior harness has exited. No concurrent runs.
set -eo pipefail
lab=${OMP_ROUTER_DIR:?}
cd "$lab"
shasum -a256 -c live/frozen.sha256
ssh oppo-find-n5 'cd ~/router-lab-v1;sha256sum -c live/inputs.sha256;cat live/inputs.sha256' |tail -1 |cmp - live/inputs.sha256
for i in 0 1 2 3 4 5;do
 while true;do
  state=$(ssh -o ConnectTimeout=12 oppo-find-n5 'cd ~/router-lab-v1/live;wc -l <results.jsonl;termux-battery-status' |python3 -c 'import json,sys;n=int(input());b=json.load(sys.stdin);print(n,b["temperature"],b["percentage"])')
  echo "$(date -u) block $i count C charge $state"
  read -r n t b <<< "$state"
  if ((n>=16*(i+1)));then break;fi
  if ((b<=20));then echo 'Charge guard';exit 2;fi
  if ! python3 -c 'import sys;sys.exit(not 0<float(sys.argv[1])<36.5)' "$t";then sleep 45;continue;fi
  ssh -o ServerAliveInterval=25 -o ServerAliveCountMax=8 oppo-find-n5 "cd ~/router-lab-v1/live; if test -f server-$i.log;then cp server-$i.log server-$i-before-$n.log;fi;bash app/experiments/router/live/block.sh $i" || {
   ssh oppo-find-n5 'termux-battery-status' |python3 -c 'import json,sys;sys.exit(json.load(sys.stdin)["temperature"]<38)' || exit 1
   sleep 45
  }
 done
done
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum live/results.jsonl >live/results.sha256 && tar cf - live/results.jsonl live/results.sha256'|tar -xf -
shasum -a256 -c live/results.sha256
