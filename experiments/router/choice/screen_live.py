import sys,json,random
from pathlib import Path
sys.path.insert(0,'natural')
from screen import old,key,v
p=Path('choice')
for f in ['natural/inputs','variations/inputs','variations/single','transfer/inputs','transfer/stressInputs','balanced/inputs','reversal/inputs','span/inputs','rank/inputs','candidate/inputs','cascade/inputs','cancel/inputs','revision/inputs','revision/initial/inputs','rethink/inputs','reviewer/inputs','whole/inputs','suffice/inputs','active/inputs','pairguard/inputs','live/inputs']:old+=json.load(open(f+'.json'))
for f in ['transfer/train','transfer/excluded','balanced/train','balanced/excluded','reversal/train','span/train','selective/cal','selective/val','reversal/excluded','candidate/train','cancel/train','revision/train','rank/train','rethink/train','whole/train','suffice/train','active/a/train','active/b/train','pairguard/b/train']:old+=[x['q'] for x in json.load(open(f+'.json'))]
keys=set(map(key,old))
data=[]
for line in (p/'questions.txt').read_text().splitlines():
 kind,fields,q=line.split('|')
 data.append(dict(kind=kind,fields=fields.split(),q=q))
matrix=v.fit_transform(old)
near=(v.transform([d['q'] for d in data])@matrix.T).max(axis=1).toarray().ravel()
for d,m in zip(data,near):
 if key(d['q']) in keys or m>=.85:print(d['q'],m)
 d['similarity']=float(m)
assert len(data)==len(set(key(d['q']) for d in data))==24 and max(near)<.85 and not keys.intersection(key(d['q']) for d in data)
random.Random(46928).shuffle(data)
(p/'test.json').write_text(json.dumps(data))
(p/'inputs.json').write_text(json.dumps([d['q'] for d in data]))
print(len(data),len(old),max(near))
