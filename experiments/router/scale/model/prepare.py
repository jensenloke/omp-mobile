"""Only synthetic training and calibration rows. Never read benchmark questions."""
import json,random,pathlib,collections
p=pathlib.Path('scale/model')
names={}
for row in (p/'phrases.txt').read_text().splitlines():
 k,a,b=row.split('|')
 names[k]=[a.split(';'),b.split(';')]
labels=list(names)+['skip']
assert len(labels)==21
(p/'labels.json').write_text(json.dumps(labels)+'\n')
def slots(k,j):
 if k in ['find','read','photoinfo','contains']:
  return dict(find=[['cat','lake','ball','mail','april','walk','train','ticket'],['tide','sold','cup']],read=[['june.txt','route.txt','lists.txt','draft.txt','map.txt','orders.txt','monday.txt','passage.txt'],['seed.txt','video.txt','place.txt']],photoinfo=[['ship.jpg','park.jpg','hall.jpg','room.jpg','town.jpg','cove.jpg','sun.jpg','road.jpg'],['bird.jpg','station.jpg','square.jpg']],contains=[['purple','gold','bright','summer','winter','wind','sea','north'],['cloud','lion','rice']])[k][j]
 return [['Orbit','Delta','Star','Falcon','Paper','Halo','Weather','Amber'],['Zip','Satellite','Tower']][j]
def norm(s):return ''.join(c for c in s.lower() if c.isalnum())
allrows=set()
for j,split in enumerate(['train','dev']):
 r=random.Random(3421+j)
 rows=[]
 def add(q,k,t):
  key=norm(q)
  if key in allrows:return
  rows.append(dict(q=q,target=k,kind=t))
  allrows.add(key)
 def phrase(k):
  return r.choice(names[k][j]).replace('@','"'+r.choice(slots(k,j))+'"').replace('#',str(r.randint(1,3)))
 def typo(w):
  indices=[i for i in range(1,len(w)-1) if w[i:i+2].isalpha() and w[i]!=w[i+1]]
  if not indices:return w
  i=r.choice(indices)
  return w[:i]+w[i+1]+w[i]+w[i+2:]
 for k in names:
  for template in names[k][j]:
   frames=['Please show me X.','Could you check X?','I need X','Can you tell me X right now?','X','Get X for me','Tell me X','What about X?','Find out X for me','Read out X on this phone','Give me X please','Show X now','Can I have X?','Report X','Check X on my device','I want X','Pull up X','Let me know X'] if not j else ['Would you mind fetching X?','I could use X','Can we see X on here','Please bring up X','I would like X now']
   for i,frame in enumerate(frames):
    x=template.replace('@','"'+r.choice(slots(k,j))+'"').replace('#',str(r.randint(1,3)))
    add(frame.replace('X',typo(x) if i%4==1 else x),k,'typo' if i%4==1 else 'direct')
  for i in range(24 if not j else 5):
   other=r.choice([a for a in names if a!=k])
   x,y=phrase(k),phrase(other)
   switch=r.choice(['I said Y but actually I want X','Check Y. Sorry, just X instead.','Ignore Y and report X.','Can you get Y? No I meant X.','Please fetch X, not Y.','Only check X. Skip Y.'] if not j else ['Forget Y. Could I get X?','X is what I need, you can drop Y.'])
   add(switch.replace('X',x).replace('Y',y),k,'change')
   no=r.choice(["Cancel my request for X.","Don't check X","I want X. Never mind.","No need to get X.","Show X. Wait, cancel that.","Ignore the request for X.","I checked X already.","I was wondering about X yesterday.","How do I check X without your help?","Please tell me X on another device.","Where can I find X in settings?","Explain how to read X.","What was X yesterday?"] if not j else ['I no longer want X.','Get X. Actually leave it.','Where would I look up X?','X on my other phone please.'])
   add(no.replace('X',x),'skip','deny')
   multi=r.choice(['Show X and also Y.','Check both X and Y','Tell me X then Y','I need X plus Y'] if not j else ['Give me X alongside Y','Could you fetch X as well as Y?'])
   add(multi.replace('X',x).replace('Y',y),'skip','multiple')
  for i in range(8 if not j else 3):
   x=phrase(k)
   a=r.choice(['Erase X','Edit X','Write X to a note','Send X to someone else','Set X to zero','Disable X','Save a log of X'] if not j else ['Please modify X.','Change X for me.'])
   add(a.replace('X',x),'skip','unsupported')
 for q in (['Hi','Good evening','How are you?','Book a flight','Give me a weather forecast','Call John','Open camera','Buy a ticket','What time is it?','Uninstall all apps','Start a timer','Delete old pictures','Navigate home','Switch off WiFi','What is your name?','Share all pictures online','Restart the phone','Turn on bluetooth','Format the SD card','Clear the cache','Install a new app','Pay the bill','Take a photo','Order food','Which yoga studio is cheaper?'] if not j else ['Hey there','Call my sister','Can you send a message?','Launch the browser','Open an app','Move my documents','Reboot the device']):add(q,'skip','other')
 r.shuffle(rows)
 print(split,len(rows),collections.Counter(d['kind'] for d in rows))
 (p/(split+'.json')).write_text(json.dumps(rows,ensure_ascii=True))
