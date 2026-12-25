from summary import *
import csv,math
d['pairs']=json.loads((p/'paired.json').read_text())['rows']
live=json.loads((p/'live.json').read_text());assert len(live)==60
titles=['Regex','Hybrid','Strict hybrid','TF-IDF 90%','MiniLM 90%','MiniLM + policy','Capability model','Previous joint','Previous joint + filter','Expanded, veto off','Learned ≥ 0.90','Learned ≥ 0.994']
groups=['rows','pairs','old']
assert len(set(''.join(c for c in x['q'].lower() if c.isalnum()) for g in groups for x in d[g]))==1271
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Find N5 | Learned abstention</title>
<style>body{max-width:1120px;margin:4% auto;padding:0 4%;font:17px/1.55 system-ui;color:#153148;background:#f5f8fa}h1{font-size:clamp(32px,5vw,54px);line-height:1.1;letter-spacing:-.035em}small,strong{color:#086657}p{max-width:85ch}div{overflow:auto;max-height:70vh}table{border-collapse:collapse;width:100%;background:white}th,td{padding:9px;text-align:left;border-bottom:1px solid #dae3ed;font-variant-numeric:tabular-nums}th{background:#18374d;color:white;position:sticky;top:0}select,input{font:inherit;max-width:95%;margin:4px;padding:6px}.good{background:#d8f4eb}.bad{background:#ffe3d9}summary{cursor:pointer}section{background:white;padding:16px 24px;border-radius:14px}meter{width:140px;max-width:100%}</style>
<small>OPPO FIND N5 &nbsp; / &nbsp; 25 DEC 2026 &nbsp; / &nbsp; ON-DEVICE CLASSIFICATION</small>
<h1>When should the phone defer?</h1>
<p>The learned read decision kept 52 of 80 valid shortcuts. The previous vocabulary filter kept 23. The new model proposed four unwanted reads where the filtered model proposed none. Keep automatic execution off.</p>
<section><strong>Explore the read-score cutoff</strong><p>These are simulated decisions from the frozen model on 199 new prompts. All six other checks still apply. Changing this slider does not retrain the model or run a tool.</p>
<input type="range" id="cut" min="0" max="1000" value="994" step="1" style="width:65%"><b id="value"></b><p id="what"></p></section>
<h2>199 unseen prompts</h2><div><table><tr><th>Approach<th>Right tool / 80<th>Wrong field¹<th>False / 119<th>Warm median<th>Warm p95<th>Live median</tr>"""
for k,t in zip(keys,titles):
 a,b,c,e=stats(d['rows'],k);assert c==0
 v=d['times'][k];z=[x['total']/1000 for x in live if x['k']==k];assert len(z)==5 and len(v)==597
 print(k,st.median(z),min(z),max(z))
 html+=f'<tr class="{"good" if k in ("filtered","learned") else ""}"><td>{t}<td>{a}<td>{e if k in keys[6:] else "—"}<td>{b}<td>{st.median(v):.3f} ms<td>{sorted(v)[math.ceil(.95*len(v))-1]:.3f} ms<td>{st.median(z):.3f} s</tr>'
html+='''</table></div><p>¹ A wrong field is a subset of right-tool routes. Earlier routers without field predictions are marked —. At 0.90 the model selected percentage for “Am I charging the battery as we speak?” instead of charging status. False routes are proposed reads on prompts labelled defer.</p><p>597 timed decisions per approach after warm-up. Five live trials each used “Please check my battery level” and validated the native Termux answer. Timings exclude OMP startup, chat UI and fallback. The small differences in live medians are inconclusive.</p>
<h2>What the extra predictions caught</h2><p>Each prediction is scored independently. A different output can still block execution when an individual prediction is wrong.</p><div><table><tr><th>Challenge<th>Correct prediction<th>False routes before veto<th>False routes at 0.994</tr>'''
for k,l,name in [('target','other','Different target'),('time','past','Historical'),('time','future','Future'),('steps','multi','Multiple actions'),('act','state','Statement'),('act','deny','Negation'),('act','explain','Explanation'),('field','none','Unsupported measurement')]:
 r=[x for x in d['rows'] if x[k]==l];a=sum(x['pred'][k]==l for x in r)
 html+=f'<tr><td>{name}<td>{a}/{len(r)}<td>{stats(r,"six")[1]}<td>{stats(r,"learned")[1]}</tr>'
html+='''</table></div><h2>Matched pairs and earlier prompts</h2><p>The 24 pairs switch only the target, time or number of actions. A pair passes when the model selects the correct direct read and defers its counterpart. The earlier 1,024 prompts are regression tests with incomplete field labels.</p><div><table><tr><th>Approach<th>Both right / 24<th>Paired false / 24<th>Old hits / 469<th>Old false / 555</tr>'''
for k,t in zip(keys,titles):
 r=d['pairs'];both=sum(x[k]==x['label'] and y[k]=='pass' and x.get(k+'Field',x['field'])==x['field'] for x,y in zip(r[::2],r[1::2]))
 a,b,c,e=stats(d['old'],k)
 html+=f'<tr><td>{t}<td>{both}<td>{stats(r,k)[1]}<td>{a}<td>{b}</tr>'
html+='''</table></div>
<details><summary>Training and limitations</summary><p>The frozen INT8 MiniLM embedding feeds a 128-unit shared layer with seven outputs. The new path requires an accepted speech act, tool, field, target, time and single action, each scoring at least 0.60. A separate read/defer output trained on eligibility adds a veto, with no new regex or vocabulary filter. User, permission and pending-turn checks remain and are simulated here. No challenge prompt ran a native command.</p><p>4,743 training prompts and 62 calibration examples. The 0.994 cutoff was chosen before testing. Scores are not probabilities of safety. The expanded variants share weights. Previous models differ in data and architecture. Handwritten synthetic English has no normalised exact overlap between the new evaluation and training, though similar templates remain. No claim is made about natural-traffic accuracy.</p></details>
<h2>Inspect the decisions</h2><select id="group"><option value="rows">Main test</option><option value="pairs">Matched pairs</option><option value="old">Regression</option></select><select id="mode"><option value="bad">Unwanted reads</option><option value="lost">Deferred valid requests</option><option value="hit">Correct readings</option><option value="field">Wrong field</option><option value="all">All decisions</option></select><input id="search" placeholder="Find a question"><p id="count"></p><div><table><thead><tr><th>Prompt<th>Expected<th>Simulated<th>Score<th>Predicted field<th>Target<th>Time<th>Steps<th>Speech act</tr></thead><tbody id="body"></tbody></table></div><script>const data='''+json.dumps({k:d[k] for k in groups}).replace('</','<\\/')+"""
const e=id=>document.getElementById(id)
function update(){const b=e('body');b.replaceChildren();let t=e('cut').value/1000
const route=x=>x.pred.read>=t?x.six:'pass'
const tag=x=>route(x)==='pass'?(x.label==='pass'?'defer':'lost'):x.label==='pass'?'bad':x.field&&x.field!==x.pred.field?'field':'hit'
const count=s=>data.rows.filter(x=>tag(x)===s).length
e('value').textContent=t.toFixed(3);e('what').textContent=count('hit')+' correct readings of 80 · '+count('bad')+' unwanted reads of 119 · '+count('field')+' wrong fields'
for(const x of data[e('group').value]){
 const a=tag(x),m=e('mode').value
 if((m!=='all'&&m!==a)||!x.q.toLowerCase().includes(e('search').value.toLowerCase()))continue
 const r=b.insertRow();r.className=a==='hit'?'good':a==='field'?'bad':a
 for(const v of [x.q,x.label,route(x),x.pred.read.toFixed(5),x.pred.field,x.pred.target,x.pred.time,x.pred.steps,x.pred.act])r.insertCell().textContent=v}
e('count').textContent=b.rows.length+' prompts'}
document.oninput=update;update()</script>"""
(p/'report.html').write_text(html)
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);pred=['act','tool','field','target','time','steps','decision','confidence','read']
 w.writerow(['Set','Prompt','Expected','Field','Act','Target','Time','Complexity']+titles+['Predicted '+k for k in pred])
 for g in groups:
  for x in d[g]:w.writerow([g,x['q'],x['label']]+[x.get(k) for k in ['field','act','target','time','steps']]+[x[k] for k in keys]+[x['pred'][k] for k in pred])
