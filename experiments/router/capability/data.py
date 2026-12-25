import json,random
from pathlib import Path
p=Path('capability')
def read(f):return json.loads(Path(f).read_text())
def key(q):return ''.join(c for c in q.lower() if c.isalnum())
old=read('policy/new.json')+read('policy/previous.json')
seen={key(x['q']) for x in old+read('classifier/train.json')+read('classifier/cal.json')}
def split(text):
 out=[]
 for line in text.strip().splitlines():
  field,qs=line.split(':',1)
  for q in qs.split('|'):
   if key(q) not in seen:
    out.append(dict(q=q,field=field));seen.add(key(q))
 return out
if __name__=='__main__':
 rng=random.Random(230)
 phrases={
 'percentage':'battery percentage|battery charge level|remaining battery percentage|remaining juice|phone battery level|battery percent|remaining battery charge|current battery level|battery readout',
 'temperature':'battery temperature|phone battery temperature|battery heat reading|battery temp|battery temperature in degrees|temperature of the battery|battery sensor temperature',
 'health':'battery health|battery health status|health of the battery|Android battery health report|battery condition|battery health rating',
 'status':'charging status|phone charging state|battery charging status|charge status|current charging state|battery status',
 'plugged':'power source|plugged in status|charger connection|phone power source|USB connection for power|external power connection',
 'free':'remaining storage space|available storage|free space on this phone|unused disk space|free gigabytes|available internal storage|free disk capacity|storage left',
 'used':'disk usage|amount of storage used|used space|occupied storage|used gigabytes|internal storage usage|percentage of storage used',
 'total':'total disk capacity|size of internal storage|total storage|total phone capacity|full size of the disk|overall disk size',
 'none':'charger temperature|temperature of the charger|wall adapter heat|temperature of the charging cable|charging wattage|maximum charging speed|power draw|power limit|wattage of the phone charger|fast charging speed|charge rate|time to full charge|maximum battery capacity|remaining hours|power consumption|screen on time|charge history|phone CPU temperature|temperature of the phone case|remaining battery on the watch|earbuds battery charge|laptop disk usage|external drive capacity|memory usage|free RAM|free cloud space|photo storage usage|drive health|file sizes|storage speed|battery age|battery wear percentage|charging efficiency|free space needed for a game|charger health|remaining battery life in minutes|space saved by cleaning up|available power of the charger'}
 lines=[]
 for k,names in phrases.items():
  for n in names.split('|'):
   for t in rng.sample('Please give me my # now|Show the current #|What is the # right now?|Check my # please|Tell me my # now|Get the # on my mobile|How about my #?|Read the # for me|Display my current #|My # right now please|Can you show my # now?|What is my # currently?|Look up the #|Report my current #|Please read out my #|Do you know the #?|What about the # on this device?|# now please'.split('|'),10):lines.append(k+':'+t.replace('#',n))
 for subject in ['my phone','this mobile','the device','my handset','this phone','my device','the phone','my mobile']:
  for k,qs in {
   'none':'Is # charging at maximum speed?|Is # getting full power?|How fast is # charging?|Is # hot?|Is # charging fast enough?|How many watts is # drawing?|How long can # run?|Is # using fast charging?|Can # charge here?|Is # charger too hot?|How warm is the charger for #?|How much power does # use?|How long until # is full?|Is # running at full power?',
   'status':'Is # charging at the moment?|Is # currently taking a charge?|Is # getting a charge now?|Is # charging or draining?',
   'plugged':'Is # plugged in now?|Is # connected to external power?|Is # on USB power?|Is # on the charger now?',
   'percentage':'How much charge remains on #?|How much juice is left on #?|How full is the battery in #?|What percentage is left on #?|Is # fully charged right now?',
   'temperature':'How hot is the battery in #?|How warm is the battery of #?',
   'free':'How many gigs are free on #?|How much room is left on #?|How much space do I have on #?',
   'used':'How full is the disk on #?|How much space is taken up on #?',
   'total':'How much storage does # have in total?'}.items():
   lines.append(k+':'+qs.replace('#',subject))
 train=split('\n'.join(lines))
 cal=split((p/'cal.txt').read_text())
 for n,x in [('train',train),('cal',cal),('previous',old)]:
  (p/(n+'.json')).write_text(json.dumps(x));print(n,len(x))
