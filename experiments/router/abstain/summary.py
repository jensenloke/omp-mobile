from pathlib import Path
import json,statistics as st,collections
p=Path('abstain')
d=json.loads((p/'results.json').read_text())
keys=list(d['times'])
def stats(rows,k):
 hits=sum(x[k]==x['label']!='pass' for x in rows)
 false=sum(x[k]!='pass' and x['label']=='pass' for x in rows)
 mismatch=sum(x[k]!='pass' and x['label']!='pass' and x[k]!=x['label'] for x in rows)
 field=sum(x[k]==x['label']!='pass' and x.get(k+'Field')!=x['field'] for x in rows if x.get('field')) if k in ('joint','filtered','cap','six','at90','learned') else 0
 return hits,false,mismatch,field
if __name__=='__main__':
 for k in keys:
  v=d['times'][k];print(k,stats(d['rows'],k),stats(d['old'],k),len(v),st.median(v),sorted(v)[int(.95*len(v))])
 for k in ['six','at90','learned']:
  print(k,[(x['q'],x[k],x.get(k+'Field')) for x in d['rows'] if x[k]!='pass' and (x['label']!=x[k] or x[k+'Field']!=x['field'])])
 for k,l in [('target','other'),('time','past'),('time','future'),('steps','multi'),('act','state'),('act','deny'),('act','explain'),('field','none')]:
  r=[x for x in d['rows'] if x[k]==l]
  print(l,len(r),sum(x['pred'][k]==l for x in r),sum(x['learned']!='pass' for x in r))
 print('old',[(x['q'],x['learned'])for x in d['old'] if x['label']=='pass' and x['learned']!='pass'][:14])
