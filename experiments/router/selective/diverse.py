from mine import *
counts=np.zeros(len(data),int)
order=np.argsort(-sim,axis=1)
rng=np.random.default_rng(895)
for j in rng.permutation(len(order)):
 selected=set()
 for m in order[j]:
  i=neg[m]
  if counts[i]>=4 or i in selected:continue
  a[3*j+len(selected),2]=i;selected.add(i);counts[i]+=1
  if len(selected)==3:break
assert counts.sum()==len(a)
print('diverse',sum(counts>0),counts.max(),sum(counts[4743:]))
(p/'diverse.json').write_text(json.dumps(a.tolist()))
