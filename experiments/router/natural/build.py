from public import *
from collections import Counter
rows=[]
def add(x,f):
 q=x['q'];exact,s,_=check(q)
 rows.append(dict(**x,field=f,label='storage' if f=='free' else 'battery' if f else 'pass',similarity=s,subset='overlap' if exact or s>=.85 else 'heldout'))
for line,f in zip((p/'phone-review.txt').read_text().splitlines(),['free',None,None,None,None,'free',None,'percentage','health','context','free']):
 date,i,q=line.split(' ',2)
 if f!='context':add(dict(src='phone',date=date,id=i,q=q),f)
a=json.load(open(p/'search.json'))
for f,indices in [('percentage',[9,20,35,81,167,168,169,170,171,334,339,350,361,363]),('health',[141,151]),('status',[53,307]),('free',[179]),(None,[3,25,33,45,57,71,80,138,139,140,142,147,155,180,181,211,214,215,224,235,236,238,302,305,306,321,322,337,338,340,341,342,343,344,345,347,348,349,356,357,360,364,365,366,367,368,369,370,371,372,391])]:
 for i in indices:add(a[i],f)
for x in pick():
 if '?' in x['q'] and x['q'] not in ['Is my battery damaged?', 'Storage Space Running Out?']:add(x,None)
for x in rows:
 if x['src'] in ['phone','ms','orcas'] and (x['field'] or x['src']=='phone'):print(x['subset'],x['field'],x['q'])
print(Counter((x['src'],x['subset'],bool(x['field'])) for x in rows))
random.Random(3721).shuffle(rows)
for n,v in [('labels',rows),('inputs',[x['q'] for x in rows])]: (p/(n+'.json')).write_text(json.dumps(v))
