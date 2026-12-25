from pathlib import Path
s=Path('contrast/train.py').read_text()
s=s.replace("N=len(Y);","N=4743;").replace("T=t.tensor(read('triples'),device='cuda')","T=t.tensor(read('hard' if hard else 'triples'),device='cuda')").replace('v=encode(I[N:]);np.save(\'before.npy\',v.cpu().numpy())','pass')
s=s.replace('t.manual_seed(125)','t.manual_seed(seed)')
s=s.replace('ix=t.cat([tri,ii]);yy=Y[ix]','ix=t.cat([tri,ii]);yy=Y[ix]')
i=s.index('  loss=contrast');j=s.index('  loss.backward',i)
s=s[:i]+'''  logits=scores(v)
  loss=0.
  for j,(weight,z) in enumerate(zip([1,1,1,1,1,1,1.5],logits)):
   ce=F.cross_entropy(z,yy[:,j],ignore_index=-100,reduction='none')
   if j==6:ce=ce*t.where(yy[:,j]==0,float(cost),1.)
   loss+=weight*(ce[30:].mean() if method=='plain' else ce.mean())
  if method=='triplet':loss+=.5*contrast
  if method=='batch':
   # Multi-negative margin with all hard negatives in the batch
   pos=(a*p).sum(1,keepdim=True)
   loss+=.5*F.cross_entropy(t.cat((pos-.10,a@n.T),1)/.085,t.zeros(len(a),dtype=t.long,device='cuda'))
'''+s[j:]
s=s.replace("v=encode(I[N:]);np.save('after.npy',v.cpu().numpy())","v=t.cat([encode(b) for b in I[len(Y):].split(32)]);np.save(out+'/after.npy',v.cpu().numpy());np.save(out+'/logits.npy',t.cat(scores(v),1).cpu().numpy())")
s=s.replace("},'encoder.safetensors')","},out+'/encoder.safetensors')").replace("tofile('net.bin')","tofile(out+'/net.bin')").replace("open('run.json'","open(out+'/run.json'")
i=s.index('t.manual_seed(seed)')
s=s[:i]+'''import os,gc
def run(out,hard,cost,method,seed):
 print('RUN',out,flush=True)
 os.makedirs(out,exist_ok=True)
'''+''.join(' '+l+'\n' for l in s[i:].splitlines())+'''
configs=[('plain',0,1,'plain'),('sample',0,1,'none'),('original',0,1,'triplet'),('cost4',0,4,'triplet'),('cost12',0,12,'triplet'),('hard',1,1,'triplet'),('hard4',1,4,'triplet'),('hard12',1,12,'triplet'),('batch',1,1,'batch'),('batch4',1,4,'batch'),('hardce',1,4,'none')]
for name,hard,cost,method in configs:
 if os.path.exists(name+'/run.json'):continue
 run(name,hard,cost,method,125)
 gc.collect();t.cuda.empty_cache()
'''
Path('selective/train.py').write_text(s)
