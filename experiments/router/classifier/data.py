import re,json,random,pathlib
def key(s):return re.sub('[^a-z0-9]','',s.lower())
old=json.load(open('comparison.json'))['rows']
refs=re.findall(r"'([^']+)'",open('router.mjs').read().split('const examples={')[1].split('\n}')[0].replace("What's","What’s"))
used={key(x['q']) for x in old}|{key(x) for x in refs}
def split(txt):
 rows=[]
 for x in txt.strip().splitlines():
  if x in ['battery','storage','pass']: label=x
  else:
   for q in x.split('|'):
    if key(q) in used:continue
    used.add(key(q));rows.append(dict(q=q,label=label))
 return rows
if __name__=='__main__':
 rng=random.Random(321)
 rows=[]
 def add(k,q):
  if key(q) not in used:
   used.add(key(q));rows.append(dict(q=q,label=k))
 B='battery level|battery percentage|battery temperature|battery health|charge status|battery readout|remaining battery|remaining charge|charging status|battery percent|battery temp|current charge level|phone battery|power level|battery details|battery status'.split('|')
 S='free space|available storage|remaining disk space|used storage|phone storage|internal storage|disk usage|free gigabytes|available space|storage stats|remaining space|disk capacity|storage left|total storage|storage usage|free storage space'.split('|')
 for label,nouns in [('battery',B),('storage',S)]:
  for n in nouns:
   for p in rng.sample('Show my #|Report the # on this phone|Please display my #|Tell me the #|Get my # now|Check the # for me|My # please|What is my # at|What’s the # on my phone|Could you give me my #|Read out my #|# right now|What is the current # of this device|Give me a quick look at my #|Can I see my #|# on this handset|I need my #|Check my # right now|Can you tell me my #|Please show the #'.split('|'),13):add(label,p.replace('#',n))
   for p in rng.sample("Don't read my #|Never check my #|Don't show the #|Skip my # for now|How do I check my #|How can I see my #|Help me find the # setting|What does # mean|Explain #|Define #|What is #|Do you know how to check #|Teach me to read #|Why is my # low|Predict my # tomorrow|What was my # yesterday|Compare my # to last week|Send my # to Max|Show my # and reboot|Check my # then close the app|If I ask show my #|What is the # on my laptop|Read my tablet's #|Check my other phone's #|My friend wants his #|How to see #|Write a tutorial about #|Translate show my #|Remember my #|My # looks odd|I checked my # already".split('|'),16):add('pass',p.replace('#',n))
 for label,units in [('battery','charge|battery|power|juice|battery charge|battery life'),('storage','space|room|disk space|storage|internal storage|storage space|free space')]:
  for unit in units.split('|'):
   for p in ['How much # remains on my phone','How much # is still left','How much # have I got','How much # do I still have','How much # is available now','How much # is remaining here','Any # left on my device','Tell me how much # I have left','How much # is left on this phone','Remaining # please']:add(label,p.replace('#',unit))
   for p in ['How much # will I need','How much # did I have','How much # does this app use','Can I get more #','Why am I losing #','How much # is on my watch','How much # on my PC','How do I save #']:add('pass',p.replace('#',unit))
 for subject in ['my phone','the phone','this phone','my device','the battery','my handset','my mobile']:
  for attr in ['plugged in','charging now','getting power','connected to a charger','on charge','charging currently','fully charged']:add('battery',f'Is {subject} {attr}?')
  for p in ['How hot is # battery','How charged is #','How full is # battery','What percentage is # at']:add('battery',p.replace('#',subject))
  for p in ['How full is # storage','How many GB are free on #','How many gigabytes are left on #','How many GB have I used on #','How much space is used on #']:add('storage',p.replace('#',subject))
  for p in ['Why is # not charging','How long until # is charged','Will # last all day','When should I charge #','Should I replace #','How do I know if # is charging','Is # charging too slowly','Why is # hot','Which apps use space on #','Is # running low on memory']:add('pass',p.replace('#',subject))
 for x in 'What is a charger|What is USB charging|Is my adapter broken|Is my charger warm|How fast is the charger|How many watts is my charger|Should I plug in|Can I recharge|My charger feels hot|Is my charger safe|What is a battery cell|What do I need to charge my phone|How full is Google Drive|Check my RAM|Free up my disk|Clear storage|Read the report|Which class costs less|Show my bank account|My laptop is charging|List my biggest photos|What time is it|How hot is it outside|Does this game fit|Tell me a story|What is free space used for|How large is the download|Show the time|Battery repair cost|Show the weather|Can I bring a mat'.split('|'):add('pass',x)
 cal=split(open('classifier/cal.txt').read())
 json.dump(rows,open('classifier/train.json','w'));json.dump(cal,open('classifier/cal.json','w'))
 print(len(rows),len(cal))
