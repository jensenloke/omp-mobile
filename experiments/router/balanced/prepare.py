import json,random,collections
from pathlib import Path
p=Path('balanced')
def load(n):return json.load(open(n+'.json'))
def save(n,a):(p/(n+'.json')).write_text(json.dumps(a))
base=load('selective/train');meta=load('selective/initial');assert len(base)==5062
D=load('transfer/test');S=load('transfer/stress')
fields=['percentage','status','plugged','health','temperature','free','used','total']
def row(q,f,k):
 direct=k=='read'
 return dict(q=q,label=('storage' if f in fields[5:] else 'battery') if direct else 'pass',tool='storage' if f in fields[5:] else 'battery',field=f,decision='read' if direct else 'defer',act={'deny':'deny','advice':'explain','statement':'state','scope':'other'}.get(k,'ask'),steps='multi' if k in ['multi','condition'] else 'single',time='past' if k=='past' else 'future' if k=='future' else 'now' if k!='time' else None,target='other' if k=='target' else 'phone')
blocks=[]
for i in range(320):
 d={x['kind']:x for x in D if x['pair']==i}
 n=next(x for x in d.values() if x['label']=='pass');s=next(x for x in S if x['pair']==i)
 f=d['clean']['field'];k=n['kind']
 if k=='time':k='future' if i//8 in [11,13] else 'past'
 blocks.append([row(d[j]['q'],f,'read') for j in ['clean','edited']]+[row(x['q'],f,k) for x in [n,s]])
orig=len(blocks)
names=[['battery percent','charge level in percent','percent left','battery level','remaining charge percentage'],['charging state','charging or discharging status','battery charge status','active charging state','charging status'],['plugged-in state','power source','charger connection','external power type','plug connection status'],['battery health','battery condition','health rating of the battery','battery health code','battery health status'],['battery temperature','battery heat in degrees','battery temp','temperature of the cell','temperature of my battery'],['unused space','free storage','storage available','free disk space','remaining space'],['occupied space','used storage','storage used','used disk space','space already taken'],['total space','total storage','storage capacity','total disk space','full capacity']]
r=random.Random(651)
def edit(n):
 words=n.split();i=r.choice([j for j,w in enumerate(words) if len(w)>3])
 w=words[i];j=r.choice([i for i in range(1,len(w)-1) if w[i].isalpha() and w[i+1].isalpha() and w[i]!=w[i+1]] or [1])
 words[i]=r.choice([w[:j]+w[j+1:],w[:j]+w[j+1]+w[j]+w[j+2:],w[:j]+w[j]+w[j:]])
 return ' '.join(words)
frames=['I only want X, not Y.','Skip Y and give me X.','Read X instead of Y.','I meant X, not Y.','Forget Y. Show X please.','Just X please, leave Y alone.','No Y thanks, only X.','Get X. No need for Y.','Check the X for me','Can you give me the X?','Show the X on this phone','Tell me my X','What is the X now?','X pls','Could you read out the X?','Report my X']
neg=[('multi','Give me X and Y.'),('target','Check X on my spare phone.'),('deny','Do not show X.'),('statement','I checked X already.'),('scope','Is my X normal?'),('past','What was X yesterday?'),('advice','How do I check X?'),('condition','Read X if I am at home.')]
seen={x['q'].lower() for x in base+sum(blocks,[])+load('selective/cal')+load('selective/val')}
for h,frame in enumerate(frames):
 for a in range(5):
  for i,f in enumerate(fields):
   j=r.choice([[1,3,4],[0,2],[1],[0,4],[3,0],[6,7],[5,7],[6,5]][i])
   n=names[i][a];m=names[j][a];e=edit(n)
   k,template=neg[(h+a+i)%8]
   q=[s.replace('X',v).replace('Y',m) for s in [frame,template] for v in [n,e]]
   if any(t.lower() in seen for t in q[0:2]):continue
   seen.update(t.lower() for t in q)
   blocks.append([row(t,f,'read' if idx<2 else k) for idx,t in enumerate(q)])
train=base+sum(blocks,[])
print('blocks',orig,len(blocks)-orig,'training rows',len(train),'unique supplements',len(set(x['q'] for x in train[len(base):])))
save('train',train);save('labels',[[ls.index(x[k]) if x.get(k) in ls else -100 for k,ls in zip(meta['tasks'],meta['labels'])] for x in train])
for name in ['cal','val']:save(name,load('selective/'+name))
for name in ['tokenize.mjs','export.py']:
 (p/name).write_text((Path('transfer')/name).read_text().replace('transfer','balanced'))
s=Path('transfer/train.py').read_text()
s=s[:s.index('  low,high=')]+'''  size=320 if method=='pairs' else (len(Y)-5062)//4
  blocks=t.cat([t.randperm(size,device='cuda') for _ in range(3)])[:149*5]
  extra=(5062+blocks[:,None]*4+t.arange(4,device='cuda')).flatten()
'''+s[s.index('  for step,ii'):]
s=s.replace('step*18:(step+1)*18','step*20:(step+1)*20')
s=s[:s.index("   if method=='batch'")]+'''   if method=='focus':
    # Increase field separation and keep the edited request close to the clean field prediction.
    fields=logits[2][-20:].reshape(5,4,-1)[:,:2]
    targets=yy[-20:,2].reshape(5,4)[:,:2]
    loss+=.8*F.cross_entropy(fields.flatten(0,1),targets.flatten())
    loss+=.15*F.kl_div(F.log_softmax(fields[:,1]/2,1),F.softmax(fields[:,0].detach()/2,1),reduction='batchmean')*4
'''+s[s.index('   loss.backward()'):]
s=s[:s.index('for name,method,seed in')]+"""for name,method,seed in [('focus','focus',125),('pairs','pairs',125),('fields','fields',125),('seed2','focus',218)]:
 if not os.path.exists(name+'/run.json'):run(name,1,4,method,seed)
 gc.collect();t.cuda.empty_cache()
"""
(p/'train.py').write_text(s)
