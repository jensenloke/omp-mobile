from sklearn.feature_extraction.text import TfidfVectorizer
import json,numpy as np
from pathlib import Path
p=Path('natural')
def key(q):return ''.join(c for c in q.lower() if c.isalnum())
old=[x['q'] for b in ['selective/train','selective/audit','selective/blind','selective/free']+[f'{b}/{f}' for b in ['classifier','multitask','capability','abstain'] for f in ['train','cal']] for x in json.load(open(b+'.json'))]
old+= [x.strip().split('|')[-1] for f in ['holdout','development','combined','cases'] for x in open(f+'.txt')]
v=TfidfVectorizer(analyzer='char',ngram_range=(3,3),dtype=np.float32)
mx=v.fit_transform(old)
def check(q):
 a=(v.transform([q])@mx.T)
 return key(q) in keys,float(a.max()),old[a.argmax()]
keys=set(map(key,old))
if __name__=='__main__':
 for line in (p/'phone-review.txt').read_text().splitlines()[:-1]:
  date,i,q=line.split(' ',2);print(i,check(q))
