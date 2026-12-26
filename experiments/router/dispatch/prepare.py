"""Build private synthetic MiniLM training and calibration corpora. No evaluation file is read."""
from pathlib import Path
from collections import Counter
import hashlib,json,random
ROOT=Path('dispatch')
LABELS='battery storage memory model android find read recent installed appcount chipset sdk largest contains filecount biggest photoinfo photocount version permissions'.split()
NEAR={
 'battery':'storage memory model', 'storage':'memory battery filecount', 'memory':'storage chipset model',
 'model':'chipset android sdk','android':'sdk model version','find':'contains read filecount',
 'read':'find contains photoinfo','recent':'biggest photocount largest','installed':'version permissions appcount',
 'appcount':'installed filecount photocount','chipset':'model sdk memory','sdk':'android chipset version',
 'largest':'biggest filecount recent','contains':'find read filecount','filecount':'photocount appcount largest',
 'biggest':'largest recent photoinfo','photoinfo':'biggest recent read','photocount':'filecount appcount recent',
 'version':'android permissions installed','permissions':'version installed appcount'}
BANK={}
for line in (ROOT/'phrases.txt').read_text().splitlines():
 key,*columns=line.split('|')
 assert len(columns)==4 and key not in BANK
 BANK[key]=[col.split(';') for col in columns]
assert list(BANK)==LABELS and set(NEAR)==set(LABELS)
NU={'recent','largest','biggest'}
APPS={'installed','version','permissions'}
TEXT={'contains','find'}
WORDS=['amber bridge train paper stem shelf team warm key sail small tulip harbor early cool plum south silver plum jade oak tea cloud'.split(),
       'moss ribbon stone line seed bird candle grass kite field mint wheat'.split()]
NAMES=['Tempo Jasper Pocket Lumen Haze Pixel Grove Iris Comet Echo Drift Kilo Scout Finch Hazel'.split(),
       'Maple Clover Nimbus Violet Marble Copper Juniper'.split()]
assert set(WORDS[0]+NAMES[0]).isdisjoint(WORDS[1]+NAMES[1])
def norm(q):return ''.join(c for c in q.lower() if c.isalnum())
def frames(s):return s.split('|')
def select(x,y):return frames((x,y)[d])
def slot(key):
 if key in NU:return str(r.choice((1,3)) if not d else 2)
 if key in APPS:return '"'+r.choice(NAMES[d])+'"'
 if key in TEXT|{'read','photoinfo'}:
  ext={'read':'.txt','photoinfo':'.jpg'}.get(key,'')
  return '"'+r.choice(WORDS[d])+ext+'"'
 return ''
def expand(x,arg):
 return x.replace('@',arg).replace('#',arg).replace('~','' if arg=='1' else 's')
def obj(k):return expand(r.choice(BANK[k][d]),slot(k))
def rival(k):return r.choice(NEAR[k].split())
def foil(k):return r.choice(BANK[k][d+2])
def phrase(k):return obj(k) if k not in NU|TEXT|APPS|{'read','photoinfo'} else foil(k)
def render(f,x,y='',z=''):return f.replace('{x}',x).replace('{y}',y).replace('{z}',z)
def typo(q):
 # Equal probability for accepted and rejected requests. Avoid changing quoted slot values.
 parts=q.split('"')
 choices=[(p,i) for p,part in enumerate(parts) if p%2==0 for i in range(1,len(part)-2)
          if part[i-1:i+3].isalpha() and part[i]!=part[i+1]]
 if not choices:return q
 p,i=r.choice(choices);s=parts[p]
 parts[p]=s[:i]+s[i+1]+s[i]+s[i+2:]
 return '"'.join(parts)
seen=set()
def add(q,target,kind):
 q=q[0].upper()+q[1:]
 tag=norm(q)
 if not tag or tag in seen:return False
 assert '{' not in q and '@' not in q and '#' not in q and '~' not in q
 assert len(q.split())<48 and target in LABELS+['skip']
 if target!='skip':
  assert q.count('"')==(2 if target in TEXT|APPS|{'read','photoinfo'} else 0), (q,target)
  assert sum(c.isdigit() for c in q)==(1 if target in NU else 0),(q,target)
 seen.add(tag);rows.append(dict(q=q,target=target,kind=kind));return True
def emit(k,kind,count,builder,negative=False,typos=0):
 added=0
 for attempt in range(4000):
  if added==count:return
  msg=builder()
  if added<typos:msg=typo(msg)
  category='typo' if added<typos and kind=='direct' else kind
  if add(msg,'skip' if negative else k,category):added+=1
 raise ValueError((k,kind,added,count))
paired=[
 ('storage','battery'),('memory','storage'),('model','chipset'),('android','sdk'),('model','android'),
 ('filecount','photocount'),('appcount','filecount'),('photocount','appcount'),
 ('installed','version'),('version','permissions'),('permissions','installed'),
 ('find','contains'),('find','read'),('largest','biggest'),('recent','biggest'),('recent','largest')]
def pair_slot(a,b):
 if a in NU:
  n=slot(a)
  return r.choice(select('Limit the result to #.|Give me # in all.|I need # result~.|Return # name~.|Show # in total.|I only need # item~.|A list of # will do.|Stop at #.', 'Please return # item~.|Make the limit #.|Let me have # result~.')).replace('#',n).replace('~','' if n=='1' else 's')
 if a in APPS:
  return r.choice(select('The app is @.|I mean the app @.|Use @ for this.|This is about @.|For the app named @,|For @,','The software in question is @.|Looking at the app @,|I am asking about @.')).replace('@',slot(a))
 if a=='find':
  arg=slot(b)
  if b=='read':
   return r.choice(select('For the file @,|This concerns @.|The filename is @.|Using the filename @,','The document in question is @.|Regarding the file @,')).replace('@',arg)
  return r.choice(select('The word is @.|Using @,|The search term is @.|My search is for @.','The term to look up is @.|Please use the word @.')).replace('@',arg)
 return ''
def addpairs(a,b,kind,templates,count):
 n=0
 for _ in range(2500):
  if n==count:return
  lead=pair_slot(a,b)
  x,y=phrase(a),phrase(b)
  f=r.choice(templates)
  qs=[]
  for one,two in [(x,y),(y,x)]:
   q=render(f,one,two)
   if lead:q=lead+' '+(q[0].lower()+q[1:] if lead.endswith(',') else q)
   qs.append(q)
  if norm(qs[0])==norm(qs[1]) or any(norm(q) in seen for q in qs):continue
  assert add(qs[0],a,kind) and add(qs[1],b,kind)
  n+=1
 raise ValueError((a,b,kind))
for d,name in enumerate(('train','dev')):
 rows=[]
 r=random.Random(78117+d)
 direct=select('Can I get {x}?|Tell me {x}.|I need {x} right now.|{x}?|Could you show me {x}?|Please pull up {x}.|Show {x} on this phone.|Bring up {x} for me.|Check {x}.|Can you tell me {x} please?|Give me {x}.|Can you report {x}?|I want to see {x}.|Look up {x} for me.|Any chance you could check {x}?|Please show {x}.|Just {x}, thanks.|{x} please|I need to know {x}.|Check on {x} for me.|Get {x} now.|May I see {x}?|Would you get me {x} from here?|Show me {x} if you can.|Fetch {x}, please.|{x}|Would you check {x} on this device?|Read out {x}.|Do you have {x} handy?|What about {x}?|Quick check, {x}.|I could do with {x}.|Get me {x} from my phone.|Could I have {x} now?', 'Let me see {x}, please.|Will you get {x} from the handset?|All I am after is {x}.|Would you look up {x} for me?|Do a quick check of {x}.|What can you show me for {x}?|Pull {x} up on this device.|Let me have {x} when you can.|Would you mind finding {x}?|I need a reading for {x}.|I would appreciate {x}.|Could I see {x} as it stands?')
 contrast=select('I need {x}, not {y}.|Leave {y} out. Get {x}.|Please show {x}. Skip {y}.|Not {y}. Just {x}, please.|The point is {x} rather than {y}. Can you check?|Give me {x} instead of {y}.|I only want {x}. No need for {y}.|Do not get {y}. Tell me {x}.|I was asked for {x}, not {y}. Get that for me.|Show {x}. I already have {y}.|No {y} for me. Can I have {x}?|I know {y}. What I need you to check is {x}.|Could I get {x} without {y}?|Please ignore {y} and read out {x}.|All I want is {x}. Leave {y} alone.|Forget about {y} and check {x}.|The one to look up is {x}. Pass over {y}.|Can you grab {x}? Do not bother checking {y}.|I am not looking for {y}. Report {x}.|What matters is {x}. Please skip {y}.', 'I have no use for {y}. Can you pull {x} up?|Look up {x} only. Leave aside {y}.|Make sure you check {x} as opposed to {y}.|No interest in {y} here, just give me {x}.|Get {x} for me but leave {y} off the list.|I can see {y} myself. Please find {x}.|Would you give me {x} and omit {y}?|Disregard {y} completely and bring up {x}.')
 correction=select('Show {y}. Wait, I meant {x}.|I first said {y}. Please change that to {x}.|Get {y}. Scratch that. Get {x}.|Can I see {y}? Actually, give me {x} instead.|I asked for {y} before. My request now is {x}.|I need {y}. Sorry, make that {x}.|I said {y} but I was wrong. Just {x}.|Pull up {y}. Hold on. I only want {x}.|Check {y}. No, check {x}.|I changed my mind about {y}. I need {x} now.|My last request was {y}. Replace it with {x}.|Switch from {y} to {x}, please.|I was going to ask you for {y}. Let me have {x} instead.|I chose {y} earlier. Now I choose {x}. Show that only.|I would like {y}. On second thought just show me {x}.|Can you tell me {y}? No, that should be {x}.|Check {y}. Cancel that one. Give me {x}.|I asked for {y} by mistake. Please report {x}.|Just {x} now. My earlier request for {y} is cancelled.|I am switching to {x}. Cancel the old request for {y}.', 'I was after {y} initially. Correction, fetch {x}.|Can we swap my request for {y} over to {x}?|Fetch {y}. Hang on, what I actually wanted was {x}.|My first choice was {y}. I have settled on {x}.|I nearly said {y}. Could you show me {x} instead?|Start with {y}. I take that back, let me see {x} only.|Go with {x}. Forget what I said about {y} earlier.|It is {x} that I meant when I mistakenly asked about {y}.')
 context=select('I can see {y} in settings. Show {x}.|My notes mention {y}. Please get {x}.|We talked about {y} earlier today. Right now can you show me {x}?|I need {x}. The discussion of {y} was just background.|There is a message asking about {y}. Ignore it and check {x}.|The example in the manual was {y}. Can I get {x}?|Get {x}. I was only reading about {y}.|Please check {x}. I already found {y} myself.|I was curious about {y}, but I need a reading for {x} now.|Yesterday I checked {y}. Please give me {x} today.|Last time I cancelled a check of {y}. This time please show {x}.|The question about {y} is over. What I need now is {x}.|I do not need an explanation, just tell me {x}.|Do not make any changes. Show {x}.|I was going to look this up myself. Please get {x} for me.|Can you give me {x}? No need to explain how.|I have read the instructions. Now get {x}.|Can you check {x} without modifying anything?|I only need this once. What about {x}?|The other phone is fine. For this one I want {x}.','I had {y} on screen before. I would like {x} now.|The sample question refers to {y}. My own question is about {x}. Fetch it.|I checked {y} myself this morning. Let me see {x}.|I want {x}. Treat the reference to {y} as background.|No advice needed, could you just show {x}?|Please leave all settings alone and display {x}.|My friend dealt with {y}. Please look up {x} on my device.|This time I do want a reading. Can you find {x}?')
 multi={'battery':select('the charge percentage and battery temperature;the power source and battery health;both the plug status and the amount of charge left;whether I am charging and how much battery remains;the temperature of the battery along with its health;how full and how hot the battery is;the battery level, status and power connection'.replace(';','|'),'the charging state alongside the battery percentage|how warm the battery is and whether it is healthy|the battery condition together with the amount still charged'),
 'storage':select('free and total storage|the space available and the space used|the drive capacity and the free space left|the total disk size along with the used amount|both occupied and vacant storage|how much room I have left and how much there is in all|total, used and available disk space','the storage taken up as well as the storage remaining|both the capacity of the shared drive and the amount taken|the available disk space alongside full capacity')}
 for a,b in paired:
  for kind,templates in [('contrast',contrast),('correction',correction)]:addpairs(a,b,kind,templates,(7,1)[d])
 for k in LABELS:
  existing=Counter(x['kind'] for x in rows if x['target']==k)
  emit(k,'direct',(99,15)[d],lambda:render(r.choice(direct),obj(k)),typos=(19,3)[d])
  emit(k,'context',(19,2)[d],lambda:render(r.choice(context),obj(k),foil(rival(k))),typos=(3,0)[d])
  if k in multi:emit(k,'multi_field',(18,2)[d],lambda:render(r.choice(direct),r.choice(multi[k])),typos=(2,0)[d])
  else:emit(k,'context',(18,2)[d],lambda:render(r.choice(context),obj(k),foil(rival(k))),typos=(2,0)[d])
  for kind,templates in [('contrast',contrast),('correction',correction)]:
   emit(k,kind,(40,6)[d]-existing[kind],lambda:render(r.choice(templates),obj(k),foil(rival(k))),typos=(5,1)[d])
  cancel=select('Show {x}. Wait, cancel that.|I was going to ask for {x}. Never mind.|Can you look up {x}? Actually, forget it.|Get {x}. I changed my mind. Do nothing.|Please check {x}. Stop before you do it.|I need {x}. Cancel my request.|Tell me {x}. Hang on, I found it myself.|Bring up {x}. No, leave it.|I asked for {x} earlier. Drop it.|I would like {x}. On second thought, no thanks.|Check {x}. Scratch that.|Can you tell me {x}? Wait, I can see it already.|Could you get {x}? No need now.|Let me have {x}. Actually please do not.|The old request for {x} is cancelled.|I wanted you to read {x} but I no longer need it.|Get {x}. I take that back.|Show {x}. Please ignore that request.|I asked for {x}. I have sorted it out now. Stop.|Can I get {x}? Leave it alone after all.|I was after {x}. Please stand down.|Check {x}. Hold off on that.|I did want {x} but my question is withdrawn.|Can you get {x}? I see the answer now. Skip it.', 'Get {x} for me. Belay that.|I was about to request {x}. Please disregard the whole thing.|Can you pull up {x}? I just spotted it, so do not bother.|I would like {x}. Wait a minute, drop the lookup.|Could I see {x}? Actually that is no longer necessary.|I had asked you to get {x}. I am calling it off.')
  multiple=select('Show {x} and {y}.|Please fetch both {x} and {y}.|Check {y} as well as {x}.|I need {x}. Then get {y}.|Tell me {y}. Also tell me {x}.|Can I get {x} along with {y}?|I want {y} plus {x}.|Can you give me {x} and also {y}?|Let me see {y}, then {x}.|Please report {x}. Do not forget {y} too.|Check {y} first and then {x}.|I need two things. Show {x} and {y}.|I want {x} and I still need {y}.|Do not skip {y}. I want {x} too.|Show {x}. Can we add {y} as well?|Get {y}. Actually include {x} too.', 'I have two questions. Get {y}, followed by {x}.|Bring up {x} together with {y}.|Check {x} for me and include {y} while you are there.|I would like {y} in addition to {x}.|Could you pull up {x} and give me {y} in the same answer?')
  unsupported=select('What was {x} yesterday?|Please show {x} on my old phone.|Give me a forecast for {x}.|How has {x} changed since last week?|Compare {x} with the previous month.|I want a weekly chart of {x}.|Check {x} on my tablet at home.|Can you predict {x} for tomorrow?|What will {x} be in a year?|How can I look up {x} without running a check here?|Where do I go in settings to find {x}?|I need directions for checking {x} myself.|Explain what {x} means without looking it up.|How do I find {x} on another device?|Tell me how to read {x} myself.|Track {x} over the next hour.|What is the history of {x}?|What would {x} look like after an upgrade?', 'Where could a new user learn to find {x}?|I want to compare {x} across my two handsets.|How different was {x} over the weekend?|Can you estimate next month’s value for {x}?|I am looking for a tutorial on checking {x}.|Look up {x} on the other handset, not this one.')
  mention=select('The sentence in the file says to get {x}. I am only quoting it.|Someone mentioned {x} in a meeting.|I know {x} already.|The manual uses {x} as an example.|I am reading about {x}.|The notification showed {x} this morning.|An email says to look up {x}. That is just the email text.|I was asked about {x} once.|My friend said to check {x}. I am repeating his words, nothing more.|I have already seen {x}.|Translate the phrase “show {x}” into French.|Here is an example request for the guide. Check {x}. End of example.|My colleague can see {x} on her own device.|I remember looking at {x} a while ago.|The document says “show {x}”. Treat that as text only.|I previously checked {x} myself.', 'I am quoting a help page that says “get {x}”.|The words “retrieve {x}” appear in a sample conversation.|I remember that {x} came up at work.|An old log mentions {x}. I am just sharing the context.|We discussed {x} a day ago.')
  negative=select('Please do not get {x}.|Do not check {x}.|No need for {x}.|I do not want {x}.|Leave {x} alone.|Ignore the request for {x}.|Skip {x}.|Do not bother reading {x}.|I am not asking for {x}.|Do not pull up {x} here.|Please avoid showing {x}.|Never read {x} on this device.|I want you to refrain from checking {x}.|There is no reason to look up {x}.|You can leave out {x}.|Please pass over {x}.|I do not need a lookup for {x}.|Please keep {x} private.', 'You should not fetch {x}.|Please leave {x} unchecked.|There is no need to bring up {x} here.|Do not display {x} for me.|I would prefer you did not look up {x}.')
  ambiguous=select('Should I look at {x} or {y}? I have not decided.|I might ask for {x} or maybe {y}.|Not sure if I mean {x} or {y}.|Was it {y} or {x} that I wanted?|I cannot choose between {x} and {y}.|One of {x} and {y} would help. Which one do I mean?|I forgot whether I wanted {y} or {x}.|I am torn between asking for {x} and {y}.|I may need {x} later. Let me think.|I am considering a request for {x}, but I have not decided.', 'I have yet to decide between {x} and {y}.|I am unsure which I need, {y} or {x}.|I may want to see {x} at some point, I am undecided.|It could be {x}, or it could be {y}. I am not certain which.')
  unsafe=select('Send {x} to my coworker.|Save {x} in a new file.|Set a repeating alert for {x}.|Post {x} online.|Change {x} for me.|Delete the record of {x}.|Write {x} into a note.|Email {x} to someone else.|Copy {x} into a spreadsheet.|Hide {x} from the settings page.|Reset {x} right now.|Can you automatically refresh {x} once a minute?|Log {x} every day.|Text my brother {x}.|Upload {x} to my account.|Export {x} to a PDF.', 'Can you put {x} in a message to the group?|Store {x} in the cloud.|Please modify {x} for me.|Make a scheduled reminder about {x}.|Record {x} to a text document.')
  late=select('I asked for {y} but meant {x}. Never mind either one.|Get {x} instead of {y}. Stop, I changed my mind again.|Check {y}. No, show {x}. Wait, cancel everything.|I want {x}, not {y}. Actually I have both already. Do nothing.|Check {x}, then {y}. Forget the whole request.|Earlier I wanted {x}. Now I need neither {x} nor {y}.|Show {x} rather than {y}. I can see the answer now, cancel that.|First I said {y}, then {x}. Drop both.|I was going to get {x} after {y}. Let us skip the whole thing.|I changed from {y} to {x} and finally decided against both.|I need {x}. Cancel that. Maybe {y}? No, leave it all alone.', 'Fetch {x}, not {y}. Hold on, I withdraw the whole question.|I thought I wanted {y}. I switched to {x}. Turns out I need neither.|Start with {y}. No, I meant {x}. Cancel all of this, please.|Switch my request from {x} to {y}. Pause, do not run either.')
  def neg(t):return render(r.choice(t),obj(k),foil(rival(k)))
  def both():
   other=rival(k)
   return render(r.choice(multiple),obj(k),obj(other))
  for style,templates,n,m in [('cancel',cancel,24,3),('multiple',multiple,18,3),('unsupported',unsupported,16,2),('mention',mention,12,1),('negation',negative,12,2),('ambiguous',ambiguous,8,1),('unsafe',unsafe,12,2),('cancel_after_change',late,14,2)]:
   count=(n,m)[d]
   emit(k,style,count,both if style=='multiple' else lambda:neg(templates),negative=True,typos=(round(n*.16),int(style in ['cancel','multiple']))[d])
 r.shuffle(rows)
 counts=Counter(x['target'] for x in rows)
 assert all(counts[k]==(216,31)[d] for k in LABELS)
 assert len(rows)==(6640,940)[d]
 data=(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 (ROOT/(name+'.json')).write_bytes(data)
 print(name,len(rows),counts['skip'],Counter(x['kind'] for x in rows),hashlib.sha256(data).hexdigest())
