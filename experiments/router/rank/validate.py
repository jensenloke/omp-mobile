from pathlib import Path
import json,collections,statistics
p=Path('rank')
def read(k):return json.loads((p/(k+'.json')).read_text())
M=read('summary');C=read('choices');R=read('forced');D=read('test');s=read('speed')
assert len(M)==41 and len(R)==28 and len(D)==1696
for k,m in M.items():
 assert len(C[k])==1696
 assert m['false']==sum(d['kind'] in ['defer','deferTypo'] and x!='pass' for d,x in zip(D,C[k]))
 if not m['toolonly']:
  assert m['by']['flip'][0]==sum(d['kind']=='flip' and x==d['label']+'.'+str(d['field']) for d,x in zip(D,C[k]))
  assert m['by']['flip'][0]+m['wrong']==m['by']['flip'][3]
for k,t in s['out'].items():
 assert len(t)==320
 print(k,'alternating median',statistics.median(t),'p95',sorted(t)[303])
checks=(p/'checked.txt').read_text().splitlines()
assert len(checks)==len((p/'phone.sha256').read_text().splitlines()) and all(x.endswith(': OK') for x in checks)
print('assets',len(checks),'temperature',min(json.loads(x)[1] for x in open(p/'thermal.jsonl')),max(s['temp']))
G=collections.defaultdict(dict)
for i,d in enumerate(D):
 if d['set']<500:G[d['set']][d['slot']]=i
assert len(G)==192 and all(len(x)==6 for x in G.values())
for k,m in M.items():
 good=[d['label']+'.'+d['field'] if d['field'] else 'pass' for d in D]
 if not m['toolonly']:
  assert m['trios']==sum(all(C[k][g[j+t]]==good[g[j+t]] for t in [0,2,4]) for g in G.values() for j in (0,1))
 assert m['by']['neither'][1]==sum(C[k][g[t]]!='pass' for g in G.values() for t in [4,5])
 if k in R:
  assert m['rank']['trios']==sum(all(R[k][g[j+t]]==(D[g[j+t]]['field'] or 'none') for t in [0,2,4]) for g in G.values() for j in (0,1))
  assert all(x=='pass' for x,q in zip(C[k],R[k]) if q=='none')
for k,a in read('detailed').items():
 v=a['all'];m=M[k]
 assert [v['trios'],v['rawTrios'],v['unwanted'],v['wrong'],v['hit']]==[m['trios'],m['rank']['trios'],m['by']['neither'][1],m['wrong'],m['by']['flip'][0]]
assert read('train')==json.load(open('span/train.json'))
assert read('ids')==json.load(open('span/ids.json'))
assert read('labels')==json.load(open('span/labels.json'))
assert len(set(read('inputs')))==1696
print('Reconstructed every three-way score and verified every none veto.')
