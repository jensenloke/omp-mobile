import json,sys
sys.path.insert(0,'natural')
from screen import key,v
qs=json.load(open('revision/inputs.json'))
parent=[r['q'] for r in json.load(open('rank/train.json'))]
assert not set(map(key,qs)).intersection(map(key,parent))
m=v.fit_transform(parent)
peak=float((v.transform(qs)@m.T).max())
print('Full rank parent overlap',peak)
assert peak<.85
