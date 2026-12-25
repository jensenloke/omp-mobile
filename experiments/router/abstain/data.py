import json,random
from pathlib import Path
p=Path('abstain')
def read(f):return json.loads(Path(f).read_text())
def key(s):return ''.join(c for c in s.lower() if c.isalnum())
old=[dict(q=x['q'],label=x['label'],field=x.get('field')) for n in ['previous','test','pairs'] for x in read('multitask/'+n+'.json')]
seen={key(x['q']) for x in old}
def add(out,q,f,a='ask',target='phone',time='now',steps='single'):
 if key(q) in seen:return
 seen.add(key(q))
 tool='pass' if f=='none' else 'storage' if f in ('free','used','total') else 'battery'
 direct=tool!='pass' and (a,target,time,steps)==('ask','phone','now','single')
 out.append(dict(q=q,act=a,tool=tool,field=f,target=target,time=time,steps=steps,decision='read' if direct else 'defer',label=tool if direct else 'pass'))
def parse(path):
 out=[]
 for line in path.read_text().splitlines():
  if not line:continue
  tags,qs=line.split(':',1)
  for q in qs.split('|'):add(out,q,*tags.split())
 return out
if __name__=='__main__':
 rng=random.Random(2512)
 tr=[]
 for x in read('multitask/train.json'):
  if x['field']=='none' or x['act']=='other':add(tr,x['q'],x['field'],x['act'],None,None,None)
  else:add(tr,x['q'],x['field'],x['act'])
 assert len(tr)==2760
 nouns={'percentage':'battery percentage|battery level|remaining charge|battery charge','health':'battery health|battery condition','status':'charging status|charge status','temperature':'battery temperature|battery temp','plugged':'power source|charger connection','free':'free space|available space|remaining storage|free disk space','used':'storage usage|used space|disk usage','total':'total storage|disk capacity'}
 for f,words in nouns.items():
  for n in words.split('|'):
   for t in ['Read my # right away','Check my # on this phone now','What is my # this instant?','Can you get the # on my device?','Tell me the # of my handset','What does my phone say about my #?','Display my # here','Let me know my #','Can you check my # for me?','Show me the # of this mobile','Give me my # on the phone','Could I get my # please?','Read me the # on this device','How is my # looking now?','What does the phone report for #?','Tell me how much # I have','How much # is left here?','Check the # of this phone','Pull up my current #','Please show me my current #']:add(tr,t.replace('#',n),f)
   for dev in rng.sample('my PC|my laptop|the MacBook|my tablet|my watch|my old phone|my earbuds|my car|my second phone|my other device|the camera|the wireless speaker|my headset|my iPad|the remote server|my desktop|the external drive|my USB stick|my cloud account|my SD card|the backup phone|my fitness band|the other handset|my friend’s phone'.split('|'),14):
    add(tr,rng.choice(['What is the # on @?','Check the # of @','Show me the # for @','Tell me how much # is left on @','Read the current # on @']).replace('#',n).replace('@',dev),f,target='other')
   for when in ['at noon','yesterday morning','last night','two hours ago','last week','at 6pm yesterday','before lunch','when I woke up','before the update','earlier today','on Monday']:
    add(tr,rng.choice(['What was my # @?','Show my # from @','How much # did I have @?','Tell me my # @']).replace('#',n).replace('@',when),f,time='past')
   for when in ['later tonight','at dinner','tomorrow','next week','after work','in two hours','by morning','at the end of the day']:
    add(tr,rng.choice(['Predict my # @','What will my # be @?','How much # will I have @?','Estimate my # @']).replace('#',n).replace('@',when),f,time='future')
   for tail in ['and email the result','then delete my downloads','and save it to a file','and text it to my sister','before shutting down','and tell me why','and open settings','then create a folder','and compare with yesterday','and show my photos','then send a message','and explain what it means','and tell me the time','and turn off wifi']:
    add(tr,rng.choice(['Read my ','Show my ','Check my ','Get my '])+n+' '+tail,f,'other',steps='multi')
   for t in ['I have my # reading','The # is right here','I see the # already','My # is on screen','My # is showing now','I just got my #','I can get my # myself','I have my current # reading now']:add(tr,t.replace('#',n),f,'state')
   for t in ["Don't tell me my current #","Do not show the # on my phone","Please don't check my # now","I don't need my # right now"]:add(tr,t.replace('#',n),f,'deny')
   for t in ['How can I check my own #?','What does my # mean?','How do I see my # on this phone?','Explain what my # tells me']:add(tr,t.replace('#',n),f,'explain')
   for t in ['Say the words read my #','Email my # to Jess','Write a message about my #','Repeat show my #','If possible later read my #']:add(tr,t.replace('#',n),f,'other',steps='multi')
 for device in ['my watch','my laptop','the tablet','my headphones','my second phone','my car','my camera','my other mobile','my mouse','the power bank','my keyboard']:
  for f,t in [('plugged','Is # plugged in now?'),('status','Is # currently charging?'),('percentage','How much charge has # got left?'),('free','How much room is left on #?'),('temperature','How hot is the battery in #?')]:add(tr,t.replace('#',device),f,target='other')
 for sub in ['my phone','this phone','my mobile','this handset','my device','my battery','this device']:
  for t in ['Is # getting charged at full power?','Is # getting too hot?','How hot is the charger on #?','Is # charging at the right speed?','Does # need more space?','How much free space do I need for #?','What is the charge speed of #?','What is the storage on # used for?','Is # charging at the right temperature?','How long can # last?','What is the maximum battery capacity of #?','How many watts is # using?','How much memory is free on #?']:add(tr,t.replace('#',sub),'none')
 for base in ['classifier/train','classifier/cal','capability/cal','multitask/cal']:seen.update(key(x['q']) for x in read(base+'.json'))
 cal=parse(p/'cal.txt')
 for n,x in [('train',tr),('cal',cal),('previous',old)]:
  (p/(n+'.json')).write_text(json.dumps(x));print(n,len(x))
