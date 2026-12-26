# Resume this sealed pilot after the prior harness has exited. No concurrent runs.
set -eo pipefail
lab=${OMP_ROUTER_DIR:?}
cd "$lab"
shasum -a256 -c choice/frozen.sha256
ssh oppo-find-n5 'cd ~/router-lab-v1;sha256sum -c choice/inputs.sha256;cat choice/inputs.sha256' |tail -1 |cmp - choice/inputs.sha256
for i in 0 1 2 3 4 5;do
 while true;do
  state=$(ssh -o ConnectTimeout=12 oppo-find-n5 'cd ~/router-lab-v1/choice;if test -e results.jsonl;then wc -l <results.jsonl;else echo 0;fi;termux-battery-status' |python3 -c 'import json,sys;n=int(input());b=json.load(sys.stdin);print(n,b["temperature"],b["percentage"])')
  echo "$(date -u) block $i count C charge $state"
  read -r n t b <<< "$state"
  if ((n>=20*(i+1)));then break;fi
  if ((b<=20));then echo 'Charge guard';exit 2;fi
  if ! python3 -c 'import sys;sys.exit(not 0<float(sys.argv[1])<37.5)' "$t";then sleep 45;continue;fi
  ssh -o ServerAliveInterval=25 -o ServerAliveCountMax=8 oppo-find-n5 "cd ~/router-lab-v1/choice; if test -f server-$i.log;then cp server-$i.log server-$i-before-$n.log;fi;bash app/experiments/router/choice/block.sh $i" || {
   ssh oppo-find-n5 'termux-battery-status' |python3 -c 'import json,sys;sys.exit(json.load(sys.stdin)["temperature"]<38)' || exit 1
   sleep 45
  }
 done
done
ssh oppo-find-n5 'cd ~/router-lab-v1 && sha256sum choice/results.jsonl >choice/results.sha256 && tar cf - choice/results.jsonl choice/results.sha256'|tar -xf -
shasum -a256 -c choice/results.sha256
