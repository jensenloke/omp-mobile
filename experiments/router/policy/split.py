import json, pathlib
p=pathlib.Path('policy')
def key(s):return ''.join(c for c in s.lower() if c.isalnum())
read=lambda f:json.load(open(f))
old=read('classifier/phone.json')
seen={key(r['q']) for r in old['rows']+old['old']+read('classifier/train.json')+read('classifier/cal.json')}
rows=[]
for line in (p/'new.txt').read_text().splitlines():
 if line in ['battery','storage','pass']:label=line;continue
 for q in line.split('|'):
  if key(q) in seen:print('excluded',q);continue
  rows.append(dict(q=q,label=label));seen.add(key(q))
print(len(rows))
(p/'new.json').write_text(json.dumps(rows))
(p/'previous.json').write_text(json.dumps([dict(q=r['q'],label=r['label']) for r in old['rows']+old['old']]))
