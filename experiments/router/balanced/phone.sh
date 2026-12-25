set -eo pipefail
cd ~/router-lab-v1
sha256sum -c balanced/phone.sha256 >balanced/checked.txt
for k in expanded focus div4 fields cost4 pairs prior seed2 repeat simple contrast replicate fixed plain divce div12 older0 older1 older2 older3 older4;do
 if [ -s balanced/$k.json ];then continue;fi
 python balanced/gate.py
 case "$k" in
  older*) args="older.mjs ${k#older}";;
  *) args="core.mjs $k test";;
 esac
 proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node balanced/$args
 echo "saved $k"
done
