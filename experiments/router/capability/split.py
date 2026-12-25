from data import *
seen.update(key(x['q']) for n in ['train','cal'] for x in read(p/(n+'.json')))
rows=split((p/'questions.txt').read_text())
for x in rows:
 x['label']='pass' if x['field']=='none' else 'storage' if x['field'] in ('free','total','used') else 'battery'
from collections import Counter
print(len(rows),Counter(x['field'] for x in rows))
(p/'test.json').write_text(json.dumps(rows))
