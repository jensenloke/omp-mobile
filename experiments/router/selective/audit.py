from metrics import *
old=read('audit')
d={}
for k,orig in [('prior','learned'),('contrast','tight')]:
 r=read(k+'-audit')['rows'];z=np.array([x[2:] for x in r])
 a=scores(z,old)
 saved=json.load(open('contrast/results.json'));saved=saved['old']+saved['rows']
 assert all(x['q']==y['q'] for x,y in zip(saved,old))
 b=np.array([x['label']=='pass' for x in old]);flags=np.array([x[0]!='pass' for x in r])
 disagreement=[(saved[i]['q'],saved[i][orig],r[i][0]) for i in range(len(old)) if saved[i][orig]!=r[i][0]]
 print(k,stats(a,legacycut),sum((b&flags)[:1271]),'mismatches',disagreement[:6])
 d[k]=dict(first1271=int((b&flags)[:1271].sum()),diff=disagreement,medianWrong=float(np.median(a['raw'][b&flags])),top=[old[i]['q'] for i in np.where(b&flags)[0]])
 for g in ['original','div4','cost4']:
  v=np.load(p/g/'after.npy'); y=np.array([r['label']!='pass' for r in cal+val]);v=v/np.linalg.norm(v,axis=1,keepdims=True)
  gram=v@v.T;np.fill_diagonal(gram,-1)
  print(g,'nearest valid-to-defer cosine',np.median(gram[y][:,~y].max(1)), 'read logit wrong on negative',np.max(np.diff(np.load(p/g/'logits.npy')[~y,-2:],axis=1)))
(p/'diagnostics.json').write_text(json.dumps(d))
