import tarfile,json
from pathlib import Path
def sources():
 with tarfile.open('/tmp/omp-msq.tgz') as f:
  for member in f:
   for l in f.extractfile(member):
    i,q=l.decode().strip().split('\t',1)
    yield 'ms',i,q
 if Path('natural/complete.tsv').exists():
  for l in open('natural/complete.tsv'):
   i,q=l.strip().split('\t',1)
   yield 'orcas',i,q
def candidates():
 seen=set()
 for src,i,q in sources():
  s=q.lower()
  if not any(w in s for w in ['battery','storage','disk space','plugged in','charging','how much space','drive space','gb left','charge left','disk usage']):continue
  if len(q)>80 or s in seen or not q.isascii():continue
  if not any(w in s for w in ['percent','is my','am i','my phone','my battery','my storage','my disk','my drive','how much space','how much storage','capacity left','charge left','level now','how much battery','current battery','this phone','this device','is phone','battery status','battery temperature','battery level','available disk','space left','how full','is it charging','battery health','how hot','remaining battery','battery remaining','how charged','my android','is the phone','gb left','is the battery charging']):continue
  seen.add(s);yield dict(src=src,id=i,q=q)
if __name__=='__main__':
 a=list(candidates());json.dump(a,open('natural/search.json','w'));print(len(a))
 for j,x in enumerate(a):
  s=x['q']
  if any(w in s for w in ['how to','how can','iphone','laptop','windows','ipad','tablet','galaxy','car battery','macbook',' on pc','how do','why ','computer','surface ','watch','hp ','dell ','mac ','android ','what does','what is a ','samsung','maximum','how long','space do i need']):continue
  print(j,s)
