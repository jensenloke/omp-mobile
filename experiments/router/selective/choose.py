from metrics import *
import sys
def values(name,phase):
 rows=read(name+'-'+phase)['rows']
 return np.array([row[2:] for row in rows])
def decision(a,t):
 return np.where((a['score']>=t)&a['gate'],a['field'],'pass')
def compare(k,z,m):
 ref=np.load(p/k/'logits.npy');v=np.load(p/k/'after.npy');arm=np.fromfile(p/(k+'-dev.bin'),dtype='<f4').reshape(-1,384)
 sc=np.sum(v*arm,1);a=scores(z,cal+val,m['cfg']);b=scores(ref,cal+val,m['cfg'])
 return dict(mean=float(sc.mean()),min=float(sc.min()),different=int((decision(a,m['cut'])!=decision(b,m['cut'])).sum()),n=len(sc))
if __name__=='__main__':
 keys=['prior','contrast','fixed','plain','cost4','div4','divce','div12']
 prior=values('prior','dev');budget=stats(scores(prior[:len(cal)],cal),legacycut)[1]
 ref=stats(scores(prior[len(cal):],val),legacycut)
 print('budget',budget,ref)
 models={};locked={};choices=[]
 for k in keys:
  if not (p/(k+'-dev.bin')).exists():continue
  z=values(k,'dev');out=fit(z,budget)
  # At a common cut a positive temperature rescales scores without changing ordering.
  for m in out.values():
   if k not in keys[:3]:m['parity']=compare(k,z,m)
  models[k]=out
  if k in keys[:3]:locked[k]=dict(cut=legacycut,kind='raw')
  else:
   def criterion(m):
    hits,fp,wrong=m['val']
    return (max(0,fp-ref[1])+wrong,-hits,fp,m['brier'])
   best=min(out.values(),key=criterion)
   locked[k]=dict(**best['cfg'],cut=best['cut'])
   choices.append((criterion(best),k))
  print(k,[(kind,m['val'],round(m['brier'],4),m.get('parity',{}).get('different')) for kind,m in out.items()],locked[k]['kind'])
 if len(models)==len(keys) and '--lock' in sys.argv:
  selected=min(choices)[1];print('primary',selected)
  for f,v in [('devstats',models),('locked',locked),('choice',dict(primary=selected,cal_budget=budget,validation_reference=ref))]:
   (p/(f+'.json')).write_text(json.dumps(v))
