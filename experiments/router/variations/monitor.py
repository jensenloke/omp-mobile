import subprocess,time,json,sys
from pathlib import Path
root=Path('variations')
def sample():
 raw=subprocess.check_output(['adb','-d','shell','dumpsys battery; dumpsys thermalservice; head -4 /proc/meminfo'],text=True,timeout=8)
 service=float(next(x.split(':')[1] for x in raw.splitlines() if x.strip().startswith('temperature:')))/10
 live=raw.split('Current temperatures from HAL:')[1].split('Current cooling devices from HAL:')[0]
 cell=float(next(x.split('mValue=')[1].split(',')[0] for x in live.splitlines() if 'mName=battery,' in x))
 level=int(raw.split('Thermal Status:')[1].splitlines()[0])
 avail=int(raw.split('MemAvailable:')[1].split()[0])/1024
 return dict(utc=time.time(),service=service,cell=cell,level=level,available=avail,usb='USB powered: true' in raw)
if __name__=='__main__':
 while True:
  s=sample()
  with open(root/'thermal.jsonl','a') as f:print(json.dumps(s),file=f)
  if 'once' in sys.argv:print(s);break
  if 'gate' in sys.argv and s['level']==0 and max(s['cell'],s['service'])<39.7 and s['available']>1800:break
  if 'gate' not in sys.argv and (root/'done.flag').exists():break
  time.sleep(5)
