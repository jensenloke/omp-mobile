import json
a=[]
for l in open('/tmp/omp-wild-08ad.jsonl'):
 x=json.loads(l);q=x['prompt'];s=q.lower()
 if len(q)<=150 and q.isascii() and any(k in s for k in ['batter','charging','disk space','disk usage','storage space','phone storage','my storage','free space','internal storage','is plugged','my charge','charger','gb left','space left','remaining storage','my disk','phone plugged','how much space']):
  a.append(dict(q=q,id=x['id']))
json.dump(a,open('natural/wild.json','w'));print(len(a))
for i,x in enumerate(a):
 if any(t in x['q'].lower() for t in ('my ','this phone','how much','what is the current','battery level','battery percentage','status')):print(i,x['q'])
