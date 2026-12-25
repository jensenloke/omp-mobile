import time,subprocess,json
while True:
 b=json.loads(subprocess.check_output(['termux-battery-status'],timeout=15))
 mem=int(next(x.split()[1] for x in open('/proc/meminfo') if x.startswith('MemAvailable:')))/1024
 s=[time.time(),b['temperature'],b['percentage'],b['plugged'],round(mem)]
 with open('candidate/thermal.jsonl','a') as f:print(json.dumps(s),file=f)
 if 0<s[1]<39.7 and s[2]>20 and mem>1800:break
 print('Paused',s,flush=True);time.sleep(12)
