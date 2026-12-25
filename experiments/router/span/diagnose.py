from pathlib import Path
import collections,json
p=Path('span')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');G=read('gold');result={}
for k in ['tagged','tagged2']:
 r=read(k);o=result[k]={}
 for t in ['all','ordinal','context','exclusion','correction']:
  sets=collections.defaultdict(dict);z=collections.Counter()
  for d,(a,b),s,(tool,field,*_) in zip(D,G,r['spans'],r['rows']):
   if d['kind']!='flip' or t!='all' and d['type']!=t:continue
   A=set(range(*a));B=set(range(*b));S=set(s)
   u,v=bool(S&A),bool(S&B)
   only=u and not v
   z[['neither','rivalOnly','targetOnly','both'][2*u+v]]+=1
   z['targetCompleteNoRival']+=int(A<=S and not v)
   sets[d['set']][d['slot']]=(only,S==A,tool==d['label'] and field==d['field'])
  for a in sets.values():
   for i,j in [(0,2),(1,3)]:
    for h,name in enumerate(['targetOnlyCue','exactCue','routeCue']):z[name]+=int(a[i][h] and a[j][h])
  o[t]=dict(z)
 print(k,o['all'],o['ordinal'])
(p/'diagnostics.json').write_text(json.dumps(result,indent=2))
