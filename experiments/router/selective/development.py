from metrics import *
out={}
for k,m in read('experiments').items():
 if k in ['contrast','prior','fixed']:continue
 z=np.load(p/k/'logits.npy')
 a=scores(z[len(cal):],val)
 out[k]=dict(common=stats(a,legacycut),negative95=float(np.percentile(a['raw'][a['neg']],95)),raw=m['raw']['val'],stack=m['stack']['val'],temp=m['temp']['val'])
 print(k,out[k]['common'],round(out[k]['negative95'],2),out[k]['raw'],out[k]['stack'])
for k in ['prior','contrast','fixed','div12','cost4','div4','divce','plain']:
 r=read(k+'-dev')['rows'][len(cal):]
 a=scores([x[2:] for x in r],val)
 print('device',k,stats(a,legacycut),read('devstats')[k][read('locked')[k]['kind']].get('parity'))
for k,d in read('diagnostics').items():print(k,d['medianWrong'],len(d['top']),len(d['diff']))
(p/'ablations.json').write_text(json.dumps(out,indent=2))
