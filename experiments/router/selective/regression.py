from metrics import *
D=read('audit')[:1271];A=[]
for k in ['prior','contrast']:
 a=scores([x[2:] for x in read(k+'-audit')['rows'][:1271]],D)
 A.append(a)
for a in A:
 n=a['neg'];print(n.sum(),(a['gate']&n).sum(),(n&(a['raw']>=legacycut)).sum(), stats(a,legacycut))
for g in A:
 print('gate x threshold',*[int((g['gate']&a['neg']&(a['raw']>=legacycut)).sum()) for a in A])
P,C=A
p0,p1=[a['neg']&a['gate']&(a['raw']>=legacycut) for a in A]
for mask in (p0&p1,p0&~p1,p1&~p0):
 print(mask.sum(),[(int(a['gate'][mask].sum()),int((a['raw'][mask]>=legacycut).sum()),float(np.median(a['raw'][mask]))) for a in A])
print([D[i]['q'] for i in np.where(p1&~p0)[0][:6]])
print('negatives',[(k,len(set(v[2] for v in read(k)))) for k in ['hard','diverse']])
