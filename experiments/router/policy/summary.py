from pathlib import Path
import json,statistics as st,collections
p=Path('policy')
d=json.loads((p/'results.json').read_text())
keys=list(d['times'])
def stats(rows,k):
 return [sum(x[k]==x['label']==l for x in rows) for l in ['battery','storage']]+[sum(x[k]!='pass' and x['label']=='pass' for x in rows),sum(x[k]!='pass' and x['label']!='pass' and x[k]!=x['label'] for x in rows)]
if __name__=='__main__':
 for k in keys:
  v=d['times'][k];print(k,stats(d['rows'],k),stats(d['old'],k),len(v),st.median(v),sorted(v)[int(.95*len(v))])
 for rows in [d['rows'],d['old']]:
  print(collections.Counter((x['reason'],x['label']=='pass') for x in rows if x['mini']!='pass'))
  print([x['q'] for x in rows if x['policy']!='pass' and x['label']!=x['policy']])
 print([(x['q'],x['reason']) for x in d['rows'] if x['mini']!='pass' and x['label']=='pass'])
