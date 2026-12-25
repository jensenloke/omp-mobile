import json,csv,collections
from pathlib import Path
p=Path('span')
def read(n):return json.loads((p/(n+'.json')).read_text())
D=read('test');G=read('gold');result={}
for k in ['tagged','tagged2']:
 r=read(k);assert len(r['spans'])==len(D)==len(G)
 result[k]={}
 with open(p/(k+'-spans.csv'),'w') as f:
  w=csv.writer(f);w.writerow(['q','target','predicted WordPiece positions','expected positions','target exact','chosen','field'])
  for t in ['all']+sorted({d['type'] for d in D if d['kind']=='flip'}):
   c=collections.Counter()
   for d,(a,b),s,(tool,field,*_) in zip(D,G,r['spans'],r['rows']):
    if d['kind']!='flip' or t!='all' and t!=d['type']:continue
    A=set(range(*a));B=set(range(*b));S=set(s)
    assert A and B and A.isdisjoint(B)
    exact=S==A;good=tool==d['label'] and field==d['field']
    c.update(n=1,exact=int(exact),rival=int(S==B),empty=int(not S),tp=len(S&A),gold=len(A),pred=len(S),correct=int(good),exactCorrect=int(exact and good),exactWrong=int(exact and tool!='pass' and not good),exactPass=int(exact and tool=='pass'))
    if t=='all':w.writerow([d['q'],d['q'][slice(*d['mark'])],s,sorted(A),exact,tool,field])
   c['f1']=2*c['tp']/(c['gold']+c['pred'])
   result[k][t]=dict(c);print(k,t,dict(c))
 result[k]['markedOnDefers']=sum(bool(s) for d,s in zip(D,r['spans']) if d['kind'] in ('defer','deferTypo'))
(p/'localization.json').write_text(json.dumps(result,indent=2))
