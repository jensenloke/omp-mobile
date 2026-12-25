set -eo pipefail
cd ~/router-lab-v1
sha256sum -c transfer/phone.sha256 >transfer/checked.txt
for k in div4 expanded cost4 repeat prior simple contrast replicate fixed plain divce div12 older0 older1 older2 older3 older4;do
 if [ -s transfer/$k.json ];then continue;fi
 python transfer/gate.py
 case "$k" in
  older*) args="older.mjs ${k#older}";;
  *) args="core.mjs $k test";;
 esac
 proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node transfer/$args
 echo "saved $k"
done
