import subprocess,json,html,time,urllib.parse
from pathlib import Path
p=Path('natural')
for term in ['battery','storage','charging','space','charger','plugged','disk','charge']:
 for page in [1,2]:
  f=p/(term+str(page)+'.json')
  if f.exists():continue
  url='https://api.stackexchange.com/2.3/search?'+urllib.parse.urlencode(dict(site='android',intitle=term,pagesize=100,page=page,sort='creation',order='desc',todate=1767225599))
  s=json.loads(subprocess.check_output(['curl','-fsSL','--retry','3','--compressed',url]))
  a=[dict(q=html.unescape(x['title']),id=x['question_id'],author=x['owner'].get('user_id'),link=x['link'],license=x.get('content_license'),name=x['owner'].get('display_name')) for x in s['items']]
  print(term,page,len(a),s['quota_remaining'],flush=True);f.write_text(json.dumps(a))
  time.sleep(s.get('backoff',1))
  if not s['has_more']:break
