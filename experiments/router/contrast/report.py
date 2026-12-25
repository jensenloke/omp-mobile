from summary import *
import csv
live=json.loads((p/'live.json').read_text())
assert len(live)==80 and len(d['rows'])==156
assert len({''.join(c for c in x['q'].lower() if c.isalnum()) for g in ['rows','old'] for x in d[g]})==1427
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Find N5 | Contrastive MiniLM</title>
<style>body{max-width:1150px;margin:4% auto;padding:0 4%;font:17px/1.55 system-ui;color:#153148;background:#f5f8fa}h1{font-size:clamp(32px,5vw,54px);line-height:1.1;letter-spacing:-.035em}small,strong{color:#086657}p{max-width:85ch}div{overflow:auto;max-height:70vh}table{border-collapse:collapse;width:100%;background:white}th,td{padding:9px;text-align:left;border-bottom:1px solid #dae3ed;font-variant-numeric:tabular-nums}th{background:#18374d;color:white;position:sticky;top:0}select,input{font:inherit;max-width:95%;margin:4px;padding:6px}.good{background:#d8f4eb}.bad{background:#ffe3d9}summary{cursor:pointer}section{background:white;padding:16px 24px;border-radius:14px}meter{width:140px;max-width:100%}</style>
<small>DGX SPARK GB10 &nbsp; / &nbsp; OPPO FIND N5 &nbsp; / &nbsp; 25 DEC 2026</small>
<h1>Can MiniLM tell two similar requests apart?</h1>
<p>Each pair asks for a supported reading and then changes one detail that should prevent a direct lookup. A pair passes only when the first prompt gets the right tool and measurement, where predicted, and the second is deferred. No test prompt triggered a tool.</p>"""
r=d['rows'];main='tight'
html+=f"""<section><strong>Fine-tuned MiniLM at 0.994</strong><h2>{sum(both(main))} of 78 pairs correct</h2>
<p>{stats(r,main)[3]} valid readings, {stats(r,main)[1]} unwanted routes and {stats(r,main)[2]} incorrect tools or fields. With the same training schedule and a frozen encoder the control passed {sum(both('fixed'))} pairs. The previous learned router passed {sum(both('learned'))}.</p></section>"""
html+='''<p><strong>Keep this in evaluation mode.</strong> On 698 earlier prompts that should have been deferred, the tuned model proposed 34 unwanted reads, up from 11 for the earlier learned model. On the new test it mistook OneDrive for phone storage and returned percentage for a charging-status question.</p>
<p>The tuned model passed 17 pairs that the frozen control missed and missed four that the control passed. All three comparisons above use the same 0.994 read cutoff. The score is not a probability that a read is safe.</p>'''
html+='<h2>Unseen pairs and on-device times</h2><div><table><tr><th>Router<th>Both right / 78<th>Valid / 78<th>False / 78<th>Wrong field¹<th>Warm median<th>Warm p95<th>Live median</tr>'
for k,t in zip(keys,names):
 a,b,c,e=stats(r,k)
 v=d['times'][k];z=[x['total']/1000 for x in live if x['k']==k];assert len(v)==468 and len(z)==5
 print(k,st.median(z),min(z),max(z))
 html+=f'<tr class="{"good" if k in ("fixed","learned","tight") else ""}"><td>{t}<td>{sum(both(k))}<td>{e}<td>{b}<td>{c if k in keys[6:] else "—"}<td>{st.median(v):.3f} ms<td>{sorted(v)[math.ceil(.95*len(v))-1]:.3f} ms<td>{st.median(z):.3f} s</tr>'
html+='''</table></div><p>¹ Wrong field or tool on a valid request. The first six approaches only select tools. Each router had 468 timed decisions after warm-up. Five rotating live trials per router used “Please check my battery level”. Timings include a verified Termux read, excluding startup, UI and fallback. Small differences are inconclusive.</p>
<h2>Where wording mattered</h2><div><table><tr><th>Change<th>Pairs<th>Previous passed<th>Control passed<th>Tuned passed<th>Tuned unwanted</tr>'''
for kind in dict.fromkeys(x['kind'] for x in r):
 rows=[x for x in r if x['kind']==kind]
 html+=f'<tr><td>{kind}<td>{len(rows)//2}<td>{sum(both("learned",rows))}<td>{sum(both("fixed",rows))}<td>{sum(both("tight",rows))}<td>{stats(rows,"tight")[1]}</tr>'
html+='''</table></div><p>All three use 0.994. Scope covers unsupported measurements. Multi covers extra steps.</p>
<details><summary>Regression on 1,271 earlier questions</summary><div><table><tr><th>Router<th>Right tool / 573<th>False / 698</tr>'''
for k,t in zip(keys,names):
 a,b,c,e=stats(d['old'],k)
 html+=f'<tr><td>{t}<td>{a}<td>{b}</tr>'
html+='''</table></div><p>Previous questions have incomplete field labels. Compare routes only.</p></details>
<details><summary>How we trained and tested</summary><p>Four GPU epochs on a DGX Spark. We mined 4,818 candidate triples from the prior 4,743 synthetic prompts. For each anchor we chose a second valid request for the same field and a semantically similar request that should defer. We sampled 1,490 triples per epoch alongside the original seven classification tasks. All six transformer layers and the head were updated. A control trained the head with a frozen encoder. This tests the combined benefit of encoder training and contrastive loss. It does not isolate the effect of the loss alone.</p><p>The INT8 export and both thresholds were frozen before the 78 English pairs were written. The phone calibration set favoured 0.994. Similar templates remain possible. The score is not a safety guarantee. User permissions and context were simulated. These are proposed reads on one phone, not live production traffic.</p></details>
<h2>Inspect the paired questions</h2><select id="model">'''+''.join(f'<option value="{k}" {"selected" if k=="tight" else ""}>{t}</option>' for k,t in zip(keys,names))+'''</select><select id="mode"><option value="all">All pairs</option><option value="bad">Unwanted read</option><option value="miss">Missed valid reading</option><option value="good">Both right</option></select><input id="search" placeholder="Find wording"><p id="count"></p><div><table><thead><tr><th>Change<th>Valid request<th>Expected<th>Proposed<th>Should defer<th>Proposed</tr></thead><tbody id="body"></tbody></table></div><script>const rows='''+json.dumps(r).replace('</','<\\/')+"""
const e=id=>document.getElementById(id)
function update(){const b=e('body');b.replaceChildren();const k=e('model').value
for(let i=0;i<rows.length;i+=2){
 const a=rows[i],z=rows[i+1],m=e('mode').value
 const miss=a[k]!==a.label||(a[k+'Field']??a.field)!==a.field,bad=z[k]!=='pass'
 if((m==='good'&&(bad||miss))||(m==='bad'&&!bad)||(m==='miss'&&!miss)||!(a.q+' '+z.q).toLowerCase().includes(e('search').value.toLowerCase()))continue
 const show=x=>x[k]==='pass'?'defer':x[k+'Field']??x[k]
 const row=b.insertRow();row.className=bad?'bad':miss?'':'good'
 for(const v of [a.kind,a.q,a.field,show(a),z.q,show(z)])row.insertCell().textContent=v}
e('count').textContent=b.rows.length+' pairs'}
document.oninput=update;update()</script>"""
(p/'report.html').write_text(html)
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Set','Pair','Change','Prompt','Expected','Field']+names+[k+' field' for k in keys[6:]]+['Tuned read score'])
 for g in ['rows','old']:
  for i,x in enumerate(d[g]):w.writerow([g,i//2+1 if g=='rows' else '',x.get('kind'),x['q'],x['label'],x.get('field')]+[x[k] for k in keys]+[x.get(k+'Field') for k in keys[6:]]+[x['pred']['read']])
