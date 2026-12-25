from pathlib import Path
import numpy as np,json
from sklearn.linear_model import LogisticRegression
p=Path('cascade')
def read(f):return json.loads(Path(f+'.json').read_text())
def get(k):
 D=read(k+'/test');X=np.fromfile(p/(k+'.bin'),'<f4').reshape(len(D),384)
 active=np.array([a[0]!='pass' for a in read(k+'/ranker')['rows']])
 simple=np.array([d['kind'] in ('clean','typo') for d in D])
 two=np.array([d['kind'] in ('flip','neither') for d in D])
 return X,active,simple,two
x,a,s,t=get('rank')
m=LogisticRegression(C=10,class_weight='balanced',max_iter=2000).fit(x[s|t],t[s|t])
x,a,s,t=get('candidate')
score=m.decision_function(x)
cut=float(np.quantile(score[a&s],.9,method='higher'))
for category in [s,t]:
 ok=a&category
 print('candidate calibration',int(ok.sum()),int((ok&(score>cut)).sum()))
(p/'gate.json').write_text(json.dumps(dict(coef=m.coef_[0].tolist(),bias=float(m.intercept_[0]),cut=cut)))
