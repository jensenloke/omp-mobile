set -eo pipefail
cd ~/router-lab-v1
sha256sum -c reversal/phone.sha256 >reversal/checked.txt
for k in swapce swaploss focus loss2 ce2 expanded div4 fields cost4 pairs prior seed2 repeat simple contrast replicate fixed plain divce div12 older0 older1 older2 older3 older4;do
 if [ -s reversal/$k.json ];then continue;fi
 python reversal/gate.py
 case "$k" in
  older*) args="older.mjs ${k#older}";;
  *) args="core.mjs $k test";;
 esac
 proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node reversal/$args
 echo "saved $k"
done
