from data import p,read
from sklearn.linear_model import LogisticRegression
import numpy as np,json
train,cal=[read(p/(f+'.json')) for f in ('train','cal')]
X=np.fromfile(p/'features.bin',dtype='<f4').reshape(-1,384)
y=np.array([x['field'] for x in train+cal])
n=len(train)
m=LogisticRegression(C=16,max_iter=600).fit(X[:n],y[:n])
probs=m.predict_proba(X[n:]);pred=m.classes_[probs.argmax(1)]
def score(t):
 ok=(probs.max(1)>=t)&(pred!='none')
 return int(sum(ok&(pred!=y[n:]))),-int(sum(ok&(pred==y[n:])))
t=min([i/100 for i in range(45,96)],key=lambda t:(*score(t),t))
print(t,score(t),score(.45))
np.concatenate([m.intercept_,m.coef_.ravel()]).astype('<f4').tofile(p/'head.bin')
(p/'head.json').write_text(json.dumps(dict(labels=m.classes_.tolist(),threshold=t)))
(p/'expected.json').write_text(json.dumps(probs.tolist()))
