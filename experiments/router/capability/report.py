from summary import *
import csv
live=json.loads((p/'live.json').read_text())
d['stress']=json.loads((p/'probes.json').read_text())
assert len(live)==49
titles=['Regex','Hybrid','Strict hybrid','TF-IDF 90%','MiniLM 90%','MiniLM + policy','Policy + capability']
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Find N5 | Tool capabilities</title>
<style>body{max-width:1080px;margin:4% auto;padding:0 4%;font:17px/1.55 system-ui;color:#153148;background:#f5f8fa}h1{font-size:clamp(32px,5vw,55px);line-height:1.12;letter-spacing:-.035em}small,strong{color:#086657}p{max-width:82ch}div{overflow:auto;max-height:68vh}table{border-collapse:collapse;width:100%;background:white}th,td{padding:10px;text-align:left;border-bottom:1px solid #dae3ed}th{background:#18374d;color:white;position:sticky;top:0}select,input{font:inherit;max-width:95%;margin:4px;padding:6px}.good{background:#d8f4eb}.bad{background:#ffe3d9}summary{cursor:pointer}</style>
<small>OPPO FIND N5 &nbsp; / &nbsp; 25 DEC 2026 &nbsp; / &nbsp; ON-DEVICE ROUTING</small>
<h1>Can the tool answer?<br>Did the user ask for a reading?</h1>
<p>The field classifier blocked all eight false routes on the main test, including charger temperature and maximum charging power. It also declined 11 valid requests. All 32 accepted requests matched the expected tool and field.</p>
<p><strong>Keep execution disabled for now.</strong> A separate stress test exposed five unwanted lookups. “I have my current battery level” is a statement. The model understood which reading it referred to and missed that no reading was requested.</p>
<h2>Unseen questions and targeted stress test</h2>
<div><table><tr><th>Approach<th>Correct / 75<th>False / 80<th>Stress false / 40<th>Warm median<th>Live median</tr>"""
for k,t in zip(keys,titles):
 a,b,c,e=stats(d['rows'],k);assert not e
 v=d['times'][k];z=[x['total']/1000 for x in live if x['k']==k];assert len(z)==7 and len(v)==465
 html+=f'<tr class="{"good" if k=="cap" else ""}"><td>{t}<td>{a+b} ({(a+b)/75:.1%})<td>{c}<td>{stats(d["stress"],k)[2]}<td>{st.median(v):.3f} ms<td>{st.median(z):.3f} s</tr>'
html+='''</table></div><p>Each router had 465 timed decisions after warm-up. Seven rotating live trials per router used “Please check my battery level”. Timings include native battery reads and response validation, excluding the chat UI, model startup and fallback. Small differences are inconclusive.</p>
<h2>Coverage by requested measurement</h2><div><table><tr><th>Field<th>Requests<th>Policy routes<th>Correct field<th>Deferred after policy</tr>'''
for f in ['percentage','temperature','health','status','plugged','free','used','total']:
 r=[x for x in d['rows'] if x['field']==f];a=sum(x['policy']!='pass' for x in r);b=sum(x['cap']!='pass' and x['predicted']==f for x in r)
 assert b==sum(x['cap']!='pass' for x in r)
 html+=f'<tr><td>{f}<td>{len(r)}<td>{a}<td>{b}<td>{a-b}</tr>'
html+='''</table></div><p>Separate fixed probes verified the presence of all eight fields on this phone. The new prototype checks that the required field exists and rejects missing values. This is a dry-run evaluation of routing. No test prompt controlled a live command.</p>
<details><summary>Method and previous questions</summary><p>MiniLM at 90% and the existing policy run first. A second linear head reuses the same embedding, predicts one of eight fields or unsupported, and requires a score of at least 85% plus a matching tool. Training used 1,202 synthetic prompts and 45 separate calibration examples. A score is not a probability of safe execution. No new regex patterns were used.</p>
<p>The model was frozen before the 155 handwritten English test prompts. Five normalised overlaps were removed. The 40 stress prompts were deliberately challenging and written after the main test. Earlier prompts have tool-level labels only. Context was simulated as eligible. This is not a sample of natural usage.</p><div><table><tr><th>617 regression prompts<th>Correct / 294<th>False / 323</tr>'''
for k,t in zip(keys,titles):
 a,b,c,e=stats(d['old'],k)
 html+=f'<tr><td>{t}<td>{a+b}<td>{c}</tr>'
html+='''</table></div></details>
<h2>Explore decisions</h2><select id="group"><option value="rows">Main test</option><option value="stress">Stress test</option><option value="old">Regression</option></select><select id="mode"><option value="all">All decisions</option><option value="bad">Remaining false routes</option><option value="stop">False routes blocked</option><option value="lost">Valid routes lost</option><option value="hit">Accepted correctly</option></select><input id="search" placeholder="Find a question"><p id="count"></p><div><table><thead><tr><th>Question<th>Expected<th>Policy<th>Predicted field<th>Final route<th>Reason</tr></thead><tbody id="body"></tbody></table></div><script>const data='''+json.dumps({k:d[k] for k in ['rows','old','stress']}).replace('</','<\\/')+"""
const e=id=>document.getElementById(id)
function update(){const b=e('body');b.replaceChildren()
for(const x of data[e('group').value]){
const tag=x.cap!=='pass'?(x.label==='pass'?'bad':'hit'):x.policy!=='pass'?(x.label==='pass'?'stop':'lost'):''
if((e('mode').value!=='all'&&e('mode').value!==tag)||!x.q.toLowerCase().includes(e('search').value.toLowerCase()))continue
const r=b.insertRow();r.className=tag==='stop'||tag==='hit'?'good':tag
for(const v of [x.q,x.field??x.label,x.policy,x.predicted??'—',x.cap,x.reason])r.insertCell().textContent=v}
e('count').textContent=b.rows.length+' questions'}
document.oninput=update;update()</script>"""
(p/'report.html').write_text(html)
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Set','Prompt','Expected','Field']+titles+['Predicted field','Score','Reason'])
 for g in ['rows','stress','old']:
  for x in d[g]:w.writerow([g,x['q'],x['label'],x.get('field')]+[x[k] for k in keys]+[x.get('predicted'),x.get('score'),x['reason']])
