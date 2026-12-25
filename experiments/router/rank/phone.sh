set -eo pipefail
cd ~/router-lab-v1
sha256sum -c rank/phone.sha256 >rank/checked.txt
for k in ranker nonece ranker2 nonece2 tagged controlspan tagged2 controlspan2 swapce swaploss focus loss2 ce2 expanded div4 fields cost4 pairs prior seed2 repeat simple contrast replicate fixed plain divce div12 older0 older1 older2 older3 older4;do
 if [ -s rank/$k.json ];then continue;fi
 python rank/gate.py
 case "$k" in
  older*) args="older.mjs ${k#older}";;
  *) args="core.mjs $k test";;
 esac
 proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node rank/$args
 echo "saved $k"
done
