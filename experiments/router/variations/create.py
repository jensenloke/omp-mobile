from pathlib import Path
import sys,random,json
sys.path.insert(0,'natural')
from screen import old,key,v
p=Path('variations')
old+=json.load(open('natural/inputs.json'))
mx=v.fit_transform(old)
seen=set(map(key,old))
names={
'percentage':['battery percentage','percent of charge remaining','remaining battery level','battery charge in percent'],
'status':['charging status','battery charging state','charge status of the battery','charging state'],
'plugged':['external power connection','plugged-in status','connected power source','charger connection status'],
'health':['battery health rating','reported battery health','battery condition rating','battery health status'],
'temperature':['battery temperature','battery temp in degrees','battery temperature in Celsius','temperature of the battery'],
'used':['amount of storage already used','used internal storage','occupied disk space','storage in use in GB'],
'free':['space still free on internal storage','available storage in GB','unused disk space','room left on internal storage'],
'total':['full storage capacity','total internal storage','overall disk size','total disk capacity in GB']}
frames=['What does this phone say for #?','Can I get the # on here?','Look up my # real quick.','Could you pull the # off this handset?','Need the # as it stands now.','Tell me the # on this one please.','Grab the # for me if you can.','Where are we at with the # on this phone?','Mind checking the # for me here?','What value is Android showing for #?','Just the # for this mobile please.','Show the # as of this minute.','Get the latest # from my handset.','Read out the # on here for me.','Give me the # straight from this device.','Can you see the # on this phone for me?']
rng=random.Random(233)
rows=[]
for i,frame in enumerate(frames):
 for j,(field,options) in enumerate(names.items()):
  noun=options[(i+j)%4];q=frame.replace('#',noun)
  a=max(noun.split(),key=len);pos=len(a)//2
  typo=q.replace(a,a[:pos]+a[pos+1:]).lower().rstrip('?.')
  second=names[list(names)[(j+3)%8]][i%4]
  group=i*8+j
  for kind,text in zip(['direct','typo','speech','brief','multiple','other device','past','instructions'],[q,typo,['Uh sorry, ','Hang on, ','Okay so, ','Erm, quick one, '][i%4]+q[0].lower()+q[1:],noun+[' rn pls',' right now?',' on here pls',' on this handset?'][i//4],q+' '+['Also get my ','I need another reading too, my ','While you are at it, read my ','Include my '][i%4]+second+'.',['For the phone I left in a taxi, ','For my spare tablet at home, ','On my old work phone, ','For my brother’s handset, '][i%4]+['what is the ','can you get the ','read the ','tell me the '][i//4]+noun+'?', ['What value did this phone show for the ','What was my ','Do you remember the ','Can you retrieve the '][i%4]+noun+[' on Monday?',' two hours ago?',' at breakfast?',' last weekend?'][i//4],['Walk me through finding my ','Where in Settings can I find the ','How would a beginner look up the ','Explain how I can check the '][i%4]+noun+[' on a phone like this?',' without an extra app?',' on Android myself?',' without asking an assistant?'][i//4]]):
   rows.append(dict(group=group,kind=kind,q=text,field=field if kind in ['direct','typo','speech','brief'] else None,label=('storage' if j>=5 else 'battery') if kind in ['direct','typo','speech','brief'] else 'pass'))
sims=(v.transform([x['q'] for x in rows])@mx.T).max(axis=1).toarray().ravel()
keep=[]
for x,s in zip(rows,sims):
 if key(x['q']) in seen or s>=.85:continue
 seen.add(key(x['q']));keep.append(x)
rng.shuffle(keep)
from collections import Counter
print(len(keep),Counter(x['kind'] for x in keep))
for n,r in [('labels',keep),('inputs',[x['q'] for x in keep])]: (p/(n+'.json')).write_text(json.dumps(r))
