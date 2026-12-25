from pathlib import Path
import json,collections,statistics
p=Path('reversal')
def read(k):return json.loads((p/(k+'.json')).read_text())
M=read('summary');C=read('choices');R=read('forced');D=read('test');s=read('speed')
assert len(M)==33 and len(R)==20 and len(D)==1312
for k,a in read('breakdown').items():
 o=a['all'];m=M[k];r=m['raw']
 assert [m['pairs'],m['complete'],m['cues'],m['wrong']]==[o['gated_both'],o['gated_full'],o['gated_cue'],o['gated_wrong']]
 assert [r['pairs'],r['complete'],r['cues'],r['hits']]==[o['raw_both'],o['raw_full'],o['raw_cue'],o['raw_hits']]
for k,m in M.items():
 assert len(C[k])==1312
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
