set -eo pipefail
cd ~/router-lab-v1
sha256sum -c candidate/phone.sha256 >candidate/checked.txt
for k in cross jointrole cross2 jointrole2 ranker nonece ranker2 nonece2 tagged controlspan tagged2 controlspan2 swapce swaploss focus loss2 ce2 expanded div4 fields cost4 pairs prior seed2 repeat simple contrast replicate fixed plain divce div12 older0 older1 older2 older3 older4;do
 if [ -s candidate/$k.json ];then continue;fi
 python candidate/gate.py
 case "$k" in
  older*) args="older.mjs ${k#older}";;
  *) args="core.mjs $k test";;
 esac
 proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node candidate/$args
 echo "saved $k"
done
