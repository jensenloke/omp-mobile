from data import *
from collections import Counter
for base in ['classifier/train','classifier/cal','capability/train','capability/cal','multitask/train','multitask/cal','abstain/train','abstain/cal']:seen.update(key(x['q']) for x in read(base+'.json'))
rows=parse(p/'questions.txt')
print(len(rows),Counter(x['act'] for x in rows),Counter(x['label'] for x in rows))
(p/'test.json').write_text(json.dumps(rows))
