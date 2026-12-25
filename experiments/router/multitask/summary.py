from pathlib import Path
import json,statistics as st,collections
p=Path('multitask')
d=json.loads((p/'results.json').read_text())
keys=list(d['times'])
def stats(rows,k):
 hits=sum(x[k]==x['label']!='pass' for x in rows)
 false=sum(x[k]!='pass' and x['label']=='pass' for x in rows)
 mismatch=sum(x[k]!='pass' and x['label']!='pass' and x[k]!=x['label'] for x in rows)
 field=sum(x[k]==x['label']!='pass' and x.get('field') and x.get(k+'Field')!=x['field'] for x in rows if x.get('field')) if k in ('joint','filtered','cap') else 0
 return hits,false,mismatch,field
if __name__=='__main__':
 for k in keys:
  v=d['times'][k];print(k,stats(d['rows'],k),stats(d['old'],k),len(v),st.median(v),sorted(v)[int(.95*len(v))])
 for k in ['cap','joint','filtered']:
  print(k,[(x['q'],x[k],x.get(k+'Field')) for x in d['rows'] if x[k]!='pass' and (x['label']!=x[k] or x[k+'Field']!=x['field'])])
 print(collections.Counter((x['act'],x['pred']['act']) for x in d['rows']))
 print('stress',[(x['q'],x['joint'],x['filtered']) for x in d['old'][-40:] if x['cap']!='pass' or x['joint']!='pass'])
