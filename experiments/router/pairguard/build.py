from pathlib import Path
import json
p=Path('pairguard')
def base(f):return (Path('active')/f).read_text()
def out(f,s):(p/f).write_text(s)
m=json.loads(base('methods.json'))
for k in ['control','guard','guard2']:m[k]=['lead','lead',k]
out('methods.json',json.dumps(m,indent=2))
for f in ['legacy.mjs','legacy.sh','thermal.py','test.sh','local.sh','finish.sh','tools.py','timing.py','check.mjs','verify.py','report.py','analyze.py','run.mjs','blind.py']:
 s=base(f).replace('active/','pairguard/').replace("'active'","'pairguard'")
 if f=='finish.sh':s+='.venv/bin/python pairguard/contrast.py "$@"\n'
 if f=='run.mjs':
  s=s.replace("from './engine","from '../active/engine").replace("from './flag","from '../active/flag").replace('second={resolve:',"second={guard:await reviewer('guard'),guard2:await reviewer('guard2'),control:await reviewer('control'),resolve:").replace("'previous','firstOnly','secondOnly','proposer','updated','checkAll'","'previous','updated','control','guard','guard2','proposer'")
 if f=='analyze.py':
  s=s[:s.index('for n,size')]+"""assert len(read('b/train'))==26856
for k in ['control','guard','guard2']:
 r=read('b/'+k+'/run')
 assert r['epochs']==3 and r['device']=='NVIDIA GB10' and min(r['deltas'])>0
"""+s[s.index('F=json.load'):]
  s=s.replace("for k,b in [('updated','previous'),","for k,b in [('guard','updated'),('guard2','updated'),('guard','control'),('control','updated'),('updated','previous'),")
 if f=='verify.py':s=s.replace("for x,y in [","for x,y in [('updated','control'),('updated','guard'),('updated','guard2'),")
 if f=='check.mjs':s=s.replace("a[head.indexOf('previous')]!==a[head.indexOf('updated')]","a[head.indexOf('updated')]!==a[head.indexOf('guard')]")
 if f=='report.py':
  s=s.replace('names=dict(previous=',"names=dict(control='Extra examples only',guard='Weighted reviewer',guard2='Weighted repeat',previous=").replace('Both new, repeat','Active repeat').replace('Both new','Active pair').replace('What is the final request?','Does the reviewer reject the wrong reading?').replace("'updated2','checkAll'","'updated2','control','guard','guard2'").replace("('updated2',names['updated2'])","('guard',names['guard']),('control',names['control'])").replace("['previous','updated','probe_previous','probe_updated']","['updated','guard']").replace("rows[i]","rows[i]")
  s=s.replace("prefix+'previous'","prefix+'updated'").replace("prefix+'updated';draw","prefix+'guard';draw").replace('previous and new selective models','scope and active selective models')
 if f=='tools.py':s=s.replace("'regex','tfidf','previous'","'regex','tfidf','control','guard','guard2','previous'")
 if f=='blind.py':
  s=s.replace("'suffice/inputs'","'suffice/inputs','active/inputs'").replace("'pairguard/a/train'","'active/a/train','active/b/train'").replace('140835','864983')
 out(f,s)
out('single.mjs',base('single.mjs').replace("const path=k.startsWith","const path=['control','guard','guard2'].includes(k)?'pairguard/b/'+k+'/':k.startsWith"))
