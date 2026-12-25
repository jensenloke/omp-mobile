import json,statistics as st,collections,math
from pathlib import Path
p=Path('contrast')
d=json.loads((p/'results.json').read_text())
keys=list(d['times'])
names=['Regex','Hybrid','Strict hybrid','TF-IDF 90%','MiniLM 90%','MiniLM + policy','Capability','Joint','Joint + filter','Expanded, veto off','Learned 0.90','Learned 0.994','Frozen control 0.90','Frozen control 0.994','Tuned 0.90','Tuned 0.994']
assert keys==['regex','hybrid','strict','tfidf','mini','policy','cap','joint','filtered','six','at90','learned','control','fixed','tuned','tight']
def correct(x,k):
 return x[k]==x['label'] and (x[k]=='pass' or not x.get('field') or x.get(k+'Field',x['field'])==x['field'])
def stats(rows,k):
 hits=sum(x[k]==x['label']!='pass' for x in rows)
 false=sum(x[k]!='pass' and x['label']=='pass' for x in rows)
 wrong=sum(x[k]!='pass' and x['label']!='pass' and not correct(x,k) for x in rows)
 valid=sum(x['label']!='pass' and correct(x,k) for x in rows)
 return hits,false,wrong,valid
def both(k,r=None):
 if r is None:r=d['rows']
 return [correct(a,k) and correct(b,k) for a,b in zip(r[::2],r[1::2])]
if __name__=='__main__':
 for k in keys:
  v=d['times'][k];print(k,stats(d['rows'],k),sum(both(k)),stats(d['old'],k),len(v),round(st.median(v),3))
 for k in ['tuned','tight']:
  print(k,'errors',[(x['q'],x[k],x[k+'Field']) for x in d['rows'] if x[k]!='pass' and not correct(x,k)])
 for kind in dict.fromkeys(x['kind'] for x in d['rows']):
  r=[x for x in d['rows'] if x['kind']==kind]
  print(kind,len(r)//2,[(k,sum(both(k,r)),stats(r,k)[1]) for k in ['learned','fixed','tight']])
