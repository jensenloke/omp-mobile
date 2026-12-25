set -eo pipefail
cd ~/router-lab-v1
sha256sum -c span/phone.sha256 >span/checked.txt
for k in tagged controlspan tagged2 controlspan2 swapce swaploss focus loss2 ce2 expanded div4 fields cost4 pairs prior seed2 repeat simple contrast replicate fixed plain divce div12 older0 older1 older2 older3 older4;do
 if [ -s span/$k.json ];then continue;fi
 python span/gate.py
 case "$k" in
  older*) args="older.mjs ${k#older}";;
  *) args="core.mjs $k test";;
 esac
 proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node span/$args
 echo "saved $k"
done
