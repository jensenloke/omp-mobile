from summary import *
import csv
live=json.loads((p/'live.json').read_text())
assert len(live)==36
titles=['Regex','Hybrid','Strict hybrid','TF-IDF 90%','MiniLM 90%','MiniLM 90% + policy']
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Find N5 | Execution policy</title>
<style>body{max-width:1060px;margin:4% auto;padding:0 4%;font:17px/1.55 system-ui;color:#163147;background:#f4f7fa}h1{font-size:clamp(32px,5vw,56px);line-height:1.1;letter-spacing:-.035em}small,strong{color:#086657}p{max-width:82ch}div{overflow:auto;max-height:65vh}table{border-collapse:collapse;width:100%;background:white}th,td{padding:10px;text-align:left;border-bottom:1px solid #dae3ed}th{background:#18374d;color:white;position:sticky;top:0}select,input{font:inherit;max-width:100%;margin:4px;padding:6px}.good{background:#d8f4eb}.bad{background:#ffe3d9}summary{cursor:pointer}</style>
<small>OPPO FIND N5 &nbsp; / &nbsp; 25 DEC 2026 &nbsp; / &nbsp; CPU · TERMUX DEBIAN</small>
<h1>Five fewer false routes cost<br>16 valid shortcuts.</h1>
<p>MiniLM with the policy correctly routed 40 of 79 supported requests, compared with 14 for regex. Both misrouted two of 80 other questions. Keep this in evaluation mode.</p>
<p><strong>Two questions still slipped through.</strong> “How hot is my phone charger right now?” asks about the charger, not the battery sensor. “Is my phone charging at full power?” requires a power measurement and a reference limit. A charging status alone cannot answer it.</p>"""
for group,title in [('rows','159 unseen prompts'),('old','458 previous prompts · regression only')]:
 rows=d[group];n=sum(x['label']!='pass' for x in rows)
 html+=f'<h2>{title}</h2><div><table><tr><th>Approach<th>Battery<th>Storage<th>Correct / {n}<th>False / {len(rows)-n}</tr>'
 for k,t in zip(keys,titles):
  a,b,c,e=stats(rows,k);assert not e
  html+=f'<tr class="{"good" if k=="policy" else ""}"><td>{t}<td>{a}<td>{b}<td>{a+b} ({(a+b)/n:.1%})<td>{c}</tr>'
 html+='</table></div>'
html+='<h2>Timing on the Find N5</h2><div><table><tr><th>Approach<th>Warm median<th>Warm p95<th>Live median<th>Live range</tr>'
for k,t in zip(keys,titles):
 v=d['times'][k];z=[x['total']/1000 for x in live if x['k']==k];assert len(z)==6 and len(v)==477
 print(k,st.median(z),min(z),max(z))
 html+=f'<tr><td>{t}<td>{st.median(v):.3f} ms<td>{sorted(v)[453]:.3f} ms<td>{st.median(z):.3f} s<td>{min(z):.2f}–{max(z):.2f} s</tr>'
html+="""</table></div><p>Each router saw 477 timed decisions after warm-up. Six rotating live trials per router used “Please check my battery level” and validated the live Termux response. Trials exclude OMP startup, permissions UI and model fallback. Small timing differences are inconclusive.</p>
<details><summary>Protocol and limits</summary><p>MiniLM and TF-IDF weights came from the previous trial. New policy data came only from the 1,359 training prompts. No new regex was written. The policy requires a standalone user turn, no pending action and an allowed tool. It rejects words absent from positive examples for the selected tool, then rejects word pairs seen at least twice in negative examples and never in positives. Unknown wording falls back to the agent.</p><p>Models and policy were frozen before new prompts were authored. One normalised duplicate was removed. The tests use handwritten English with similar wording to some training prompts. All context flags were simulated as eligible. No question in either evaluation set executed a tool. Only the fixed live probe read the battery. A false route means a proposed direct read on a prompt labelled defer. No cross-tool errors were observed.</p></details>
<h2>Explore decisions</h2><select id="group"><option value="rows">New set</option><option value="old">Previous sets</option></select><select id="mode"><option value="all">All decisions</option><option value="bad">Remaining false routes</option><option value="stop">False routes blocked</option><option value="lost">Valid routes lost</option><option value="new">Correct gains over regex</option></select><input id="search" placeholder="Find a question"><p id="count"></p><div><table><thead><tr><th>Question<th>Expected<th>Regex<th>MiniLM<th>With policy<th>Policy reason</tr></thead><tbody id="body"></tbody></table></div><script>const data="""+json.dumps({k:d[k] for k in ['rows','old']}).replace('</','<\\/')+"""
const e=id=>document.getElementById(id)
function update(){const b=e('body');b.replaceChildren()
for(const x of data[e('group').value]){
const tag=x.policy!=='pass'&&x.label==='pass'?'bad':x.mini!=='pass'&&x.policy==='pass'?(x.label==='pass'?'stop':'lost'):x.policy!=='pass'&&x.regex==='pass'?'new':''
if((e('mode').value!=='all'&&e('mode').value!==tag)||!x.q.toLowerCase().includes(e('search').value.toLowerCase()))continue
const r=b.insertRow();r.className=tag==='stop'||tag==='new'?'good':tag
for(const k of ['q','label','regex','mini','policy','reason'])r.insertCell().textContent=x[k]}
e('count').textContent=b.rows.length+' questions'}
document.oninput=update;update()</script>"""
(p/'report.html').write_text(html)
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Set','Prompt','Expected']+titles+['Reason'])
 for g in ['rows','old']:
  for x in d[g]:w.writerow([g,x['q'],x['label']]+[x[k] for k in keys]+[x['reason']])
