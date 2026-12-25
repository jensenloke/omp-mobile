from pathlib import Path
p=Path('selective')
s=(p/'train.py').read_text().split('configs=')[0].replace("read('hard' if hard else 'triples')","read('diverse')").replace("for epoch in range(4):","for epoch in range(4):")
s+="""
for name,cost,method,seed in [('div',1,'triplet',125),('div4',4,'triplet',125),('div12',12,'triplet',125),('divbatch',4,'batch',125),('divce',4,'none',125),('replica',4,'triplet',218)]:
 if os.path.exists(name+'/run.json'):continue
 run(name,1,cost,method,seed)
 gc.collect();t.cuda.empty_cache()
"""
(p/'divtrain.py').write_text(s)
