import gzip,hashlib
p='/tmp/omp-orcas.tsv.gz'
assert hashlib.md5(open(p,'rb').read()).hexdigest()=='519c5f522294406e3b0574d7d53cf233'
with gzip.open(p) as f,open('natural/complete.tsv','wb') as w:
 for j,line in enumerate(f):
  s=line.lower()
  if b'battery' in s or b'storage' in s or b'disk space' in s or b'charging' in s or b'how much space' in s or b'plugged in' in s or b'charge left' in s or b'gb left' in s or b'drive space' in s or b'disk usage' in s:w.write(line)
print(j+1)
