import numpy as np,json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from pathlib import Path
root=Path('classifier')
read=lambda n:json.loads((root/(n+'.json')).read_text())
train,cal=read('train'),read('cal')
n=len(train)
docs=[r['q'].lower().replace('’',"'") for r in train+cal]
labels=[r['label'] for r in train+cal]
v=TfidfVectorizer(token_pattern=r"[a-z0-9]+",ngram_range=(1,2))
v.fit(docs[:n])
for name,x in [('tfidf',v.transform(docs)),('mini',np.array(read('features')))]:
 model=LogisticRegression(C=10,max_iter=1000,tol=1e-7).fit(x[:n],labels[:n])
 probs=model.predict_proba(x[n:])
 pred=model.classes_[probs.argmax(1)]
 gold=np.array(labels[n:])
 def evaluate(t):
  route=np.where(probs.max(1)>=t,pred,'pass')
  return int(((route==gold)&(route!='pass')).sum()),int(((route!=gold)&(route!='pass')).sum())
 candidates=[t/100 for t in range(50,101)]
 t=min(candidates,key=lambda t:(evaluate(t)[1],-evaluate(t)[0],t))
 print(name,'threshold',t,evaluate(t),'at 0.50',evaluate(.5))
 meta=dict(classes=model.classes_.tolist(),threshold=t,check=probs.tolist())
 if name=='tfidf':meta.update(vocab=v.get_feature_names_out().tolist())
 (root/(name+'.json')).write_text(json.dumps(meta,separators=(',',':')))
 np.concatenate([model.intercept_,model.coef_.ravel(),v.idf_ if name=='tfidf' else []]).astype('<f4').tofile(root/(name+'.bin'))
