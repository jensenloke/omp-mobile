import json,random
from pathlib import Path
P=Path('transfer')
def get(n):return json.load(open(n+'.json'))
def put(n,a):(P/(n+'.json')).write_text(json.dumps(a))
base=get('selective/train'); meta=get('selective/initial'); V=get('variations/labels')
fields=['percentage','status','plugged','health','temperature','used','free','total']
def annotate(d):
 k=d['kind'];f=fields[d['group']%8]; t='storage' if f in fields[5:] else 'battery'
 assert not d['field'] or f==d['field']
 return dict(q=d['q'],act='explain' if k=='instructions' else 'ask',tool=t if k!='multiple' else None,field=f if k!='multiple' else None,target='other' if k=='other device' else 'phone',time='past' if k=='past' else 'now',steps='multi' if k=='multiple' else 'single',decision='read' if d['field'] else 'defer',label=d['label'])
added=list(map(annotate,V))
for d,q in zip([x for x in V if x['kind']=='direct'],get('variations/single'),strict=True):added.append(dict(annotate(d),q=q))
def key(q):return ''.join(c for c in q.lower() if c.isalnum())
seen={key(x['q']) for x in base+added+get('selective/cal')+get('selective/val')}
r=random.Random(907)
extra=[]
for x in added[:1005]+base[:4743]:
 if not x.get('field') or x['field']=='none' or x.get('act') not in ('ask','explain'):continue
 q=x['q'];words=q.split();ii=[i for i,w in enumerate(words) if len(w.strip('?.!, '))>=4]
 if not ii:continue
 i=r.choice(ii);w=words[i];j=r.randrange(1,len(w.strip('?.!, '))-1)
 words[i]=r.choice([w[:j]+w[j+1:],w[:j]+w[j+1]+w[j]+w[j+2:],w[:j]+w[j]+w[j:]])
 text=r.choice(['','','','oh um ','ok so ','actually '])+' '.join(words)
 if key(text) in seen:continue
 seen.add(key(text));extra.append(dict(x,q=text))
 if len(extra)==1400:break
train=base+added+extra
print(len(base),len(added),len(extra),sum(x['decision']=='read' for x in extra))
put('train',train)
put('labels',[[ls.index(x[k]) if x.get(k) in ls else -100 for k,ls in zip(meta['tasks'],meta['labels'])] for x in train])
put('cal',get('selective/cal'));put('val',get('selective/val'))
s=Path('selective/tokenize.mjs').read_text().replace('selective/','transfer/')
(P/'tokenize.mjs').write_text(s)
s=Path('selective/divtrain.py').read_text().replace("ix=t.cat([tri,ii]);yy=Y[ix]", """supp=extra[step*18:(step+1)*18]
   ix=t.cat([tri,ii,supp]);yy=Y[ix]""").replace('total=0;steps=0',"""total=0;steps=0
  low,high={'repeat':(0,4743),'aug':(5062,6193),'robust':(5062,len(Y))}[method]
  extra=t.cat([low+t.randperm(high-low,device='cuda') for _ in range(3)])[:149*18]""").replace("if method=='triplet':loss+=.5*contrast","loss+=.5*contrast")
s=s[:s.index('for name,cost,method,seed in')]+"""for name,method,seed in [('expanded','robust',125),('simple','aug',125),('repeat','repeat',125),('replicate','robust',218)]:
 if not os.path.exists(name+'/run.json'):run(name,1,4,method,seed)
 gc.collect();t.cuda.empty_cache()
"""
(P/'train.py').write_text(s)
(P/'export.py').write_text(Path('selective/export.py').read_text().replace("Path('selective')","Path('transfer')"))
