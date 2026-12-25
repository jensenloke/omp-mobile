from pathlib import Path
import json,csv,collections
p=Path('reversal')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('test')
G=collections.defaultdict(dict)
for i,x in enumerate(D):
 if x['kind']=='flip':G[x['set']][x['slot']]=i
S={}
for k in ['swaploss','swapce','loss2','ce2','focus']:
 r=get(k)['rows'];s={}
 for style in ['choice','priority','known','exclusion','all']:
  z=collections.Counter()
  for idx in G.values():
   ix=[idx[j] for j in range(4)]
   if style!='all' and D[ix[0]]['type']!=style:continue
   f=[D[i]['field'] for i in ix]
   for mode in ['raw','gated']:
    pred=[r[i][1] if mode=='raw' or r[i][0]!='pass' else 'pass' for i in ix]
    ok=[x==y for x,y in zip(f,pred)]
    z[mode+'_hits']+=sum(ok)
    z[mode+'_both']+=int(ok[0] and ok[1])+int(ok[2] and ok[3])
    z[mode+'_cue']+=int(ok[0] and ok[2])+int(ok[1] and ok[3])
    z[mode+'_full']+=int(all(ok))
    z[mode+'_wrong']+=sum(x!='pass' and x!=y for x,y in zip(pred,f))
    if mode=='raw':
     z['always_first']+=int(pred==[f[0],f[1],f[0],f[1]])
     z['always_last']+=int(pred==[f[1],f[0],f[1],f[0]])
     z['constant']+=int(len(set(pred))==1)
  s[style]=dict(z)
  if style=='all' or k=='swaploss':print(k,style,dict(z))
 S[k]=s
(p/'breakdown.json').write_text(json.dumps(S,indent=2))
