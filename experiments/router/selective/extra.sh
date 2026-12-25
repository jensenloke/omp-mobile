set -eo pipefail
for k in "$@";do
 if [ -s "selective/$k-free.json" ];then continue;fi
 until python3 -c "from selective.monitor import sample;s=sample();print(s);exit(0 if s['level']==0 and s['available']>1800 and max(s['cell'],s['service'])<39.7 else 1)"; do sleep 10;done
 bash selective/phone.sh free "$k"
done
