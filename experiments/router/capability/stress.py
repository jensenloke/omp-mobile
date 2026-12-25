from data import *
for n in ['train','cal','test']:seen.update(key(x['q']) for x in read(p/(n+'.json')))
rows=split((p/'stress.txt').read_text());print(len(rows))
(p/'stress.json').write_text(json.dumps(rows))
