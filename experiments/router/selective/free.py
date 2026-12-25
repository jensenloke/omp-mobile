import collections
from metrics import *
from sklearn.feature_extraction.text import TfidfVectorizer
old=[x['q'] for x in read('audit')+read('train')+read('blind')]
for b in ['classifier','multitask','capability','abstain']:
 for f in ['train','cal']:old.extend(x['q'] for x in json.load(open(b+'/'+f+'.json')))
v=TfidfVectorizer(analyzer='char',ngram_range=(3,3))
mx=v.fit_transform(old)
r=[]
for l in (p/'freeform.txt').read_text().splitlines():
 f,q=l.split('|')
 if (v.transform([q])@mx.T).max()>=.85:continue
 r.append(dict(q=q,label='pass' if f=='pass' else 'storage' if f in ['total','free','used'] else 'battery',field=None if f=='pass' else f))
print(len(r),collections.Counter(x['label'] for x in r))
(p/'free.json').write_text(json.dumps(r));(p/'freeInputs.json').write_text(json.dumps([x['q'] for x in r]))
