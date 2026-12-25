import json,random
from pathlib import Path
p=Path('multitask')
def read(f):return json.loads(Path(f).read_text())
def key(q):return ''.join(c for c in q.lower() if c.isalnum())
old=[dict(q=x['q'],label=x['label'],field=x.get('field')) for n in ['previous','test','probes'] for x in read('capability/'+n+'.json')]
seen={key(x['q']) for x in old}
def tool(f):return 'pass' if f=='none' else 'storage' if f in ['free','used','total'] else 'battery'
def add(out,q,a,f):
 if key(q) in seen:return
 seen.add(key(q));out.append(dict(q=q,act=a,field=f,tool=tool(f),label=tool(f) if a=='ask' else 'pass'))
def parse(path):
 out=[]
 for line in path.read_text().splitlines():
  if not line:continue
  tags,qs=line.split(':',1);a,f=tags.split()
  for q in qs.split('|'):add(out,q,a,f)
 return out
if __name__=='__main__':
 rng=random.Random(714)
 train=[]
 for x in read('capability/train.json'):add(train,x['q'],'ask',x['field'])
 nouns={'percentage':'battery level|charge percentage|battery charge|remaining battery|battery percentage|remaining juice','temperature':'battery temperature|phone battery temperature|battery temp','health':'battery health|Android battery health|battery condition','status':'charging status|phone charging state|battery status','plugged':'power source|charger connection|external power status','free':'free space|available storage|remaining disk space|free storage|space left','used':'storage usage|used disk space|occupied storage','total':'total storage|disk capacity|total storage capacity'}
 forms={
 'ask':'Check my #|Show my #|My # please|What is my #?|Can you show me my #?|Read my # now|Could I see my #?|Tell me my #|How about my # now?|What is the # on my phone?|Display my # please|I need to know my #|Current # please|Please check my #|Give me my #|Get the # now|Check my current #|Can you tell me my #?',
 'state':'My # is available|I have my #|I already know my #|I checked my #|I can see the # now|I saw my #|Here is my #|I have the # now|My # is fine|I know the # already|I have just seen my #|My # looks normal',
 'deny':"Don't show my #|Do not check my #|No need to tell me my #|Skip checking my #|Never show my #|I do not want my #|Avoid reading the #|Please don't tell me my #|I didn't ask for my #|Don't check the # now",
 'explain':'How do I check my #?|Explain #|What does # mean?|Where is the # setting?|How can I view my #?|What is #?|Teach me about #|How to see my #?|Why is my # like this?|Tell me how to show my #',
 'other':'Check my # and send it to Bob|Text my # to Lee|Read my # then clear the log|Only check my # tomorrow|Translate check my #|Repeat the words show my #|If I ask later check my #|Remind me to check my #|Write a script for my #|What if I check my # later?'}
 for f,names in nouns.items():
  for name in names.split('|'):
   for a,templates in forms.items():
    for t in rng.sample(templates.split('|'),15 if a=='ask' else 7):add(train,t.replace('#',name),a,f)
 for subject in ['my phone','my mobile','my handset','my device','this phone','this device','the phone']:
  for f,adjs in [('plugged',['plugged in','connected to the charger','on USB power']),('status',['charging','charging now','taking a charge']),('percentage',['fully charged','at full charge','at 50 percent'])]:
   for adj in adjs:
    add(train,subject+' is '+adj,'state',f)
    add(train,'Is '+subject+' '+adj+'?','ask',f)
    add(train,"Don't check if "+subject+' is '+adj,'deny',f)
  for t in ['How hot is the charger for #?','How much power is # drawing?','Will # last until lunch?','Is # charging at full power?','Is # running hot?','How fast is # charging?','How much memory is free on #?','How big is the screen on #?','How much charge did # have yesterday?','Is # charger hot?','How much space is used by games on #?']:add(train,t.replace('#',subject),'ask','none')
 for subject in ['my laptop','my watch','my car','my tablet','my power bank','my earbuds','my Mac','Google Drive','the SD card','my second phone']:
  for t in ['Show the storage on #','How much battery is left on #?','Is # charging?','Show the charge level on #','How full is #?','How much free space is on #?','Show the battery health on #']:add(train,t.replace('#',subject),'ask','none')
 for f,s in [('percentage','I have some charge left|My battery is fully charged now|My battery level is low|The charge is full|My charge level is high'),('free','I have space left|I have lots of free space|My free space is low|There is room on my phone|My phone has free storage'),('used','My phone is full|My storage is almost full|My disk is full now'),('temperature','My phone battery is hot|My battery is warm|The battery is getting hot')]:
  for q in s.split('|'):add(train,q,'state',f)
 for base in ['classifier/train','classifier/cal','capability/cal']:seen.update(key(x['q']) for x in read(base+'.json'))
 cal=parse(p/'cal.txt')
 for n,x in [('train',train),('cal',cal),('previous',old)]:
  (p/(n+'.json')).write_text(json.dumps(x));print(n,len(x))
