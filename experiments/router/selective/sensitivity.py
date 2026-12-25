from metrics import *
D=read('blind');idx=np.argsort(read('order'))
for k in read('locked'):
 z=np.array([x[2:] for x in read(k+'-test')['rows']])[idx]
 a=scores(z,D)
 print(k,stats(a,legacycut))
for k,cfg in read('locked').items():
 F=read('free');a=scores([r[2:] for r in read(k+'-free')['rows']],F,cfg)
 for i in np.where(a['gate']&(a['score']>=cfg['cut'])&~a['ok'])[0]:print(k,F[i]['q'],F[i]['field'],a['field'][i])
