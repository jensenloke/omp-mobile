from pathlib import Path
import numpy as np,json
p=Path('selective')
data=json.load(open(p/'train.json'))
v=np.fromfile(p/'mine.bin',dtype='<f4').reshape(-1,384)
a=np.array(json.load(open('contrast/triples.json')))
neg=np.array([i for i,r in enumerate(data) if r['decision']=='defer'])
sim=v[a[::3,0]]@v[neg].T
a[:,2]=neg[np.argsort(-sim,axis=1)[:,:3].reshape(-1)]
print('hard negatives',len(set(a[:,2])),(a[:,2]>=4743).sum())
(p/'hard.json').write_text(json.dumps(a.tolist()))
