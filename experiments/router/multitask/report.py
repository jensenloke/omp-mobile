from summary import *
import csv
live=json.loads((p/'live.json').read_text())
d['pairs']=json.loads((p/'paired.json').read_text())['rows']
assert len(live)==45
titles=['Regex','Hybrid','Strict hybrid','TF-IDF 90%','MiniLM 90%','MiniLM + policy','Previous capability model','Joint model','Joint + vocabulary filter']
groups=['rows','pairs','old']
assert len(set(''.join(c for c in x['q'].lower() if c.isalnum()) for g in groups for x in d[g]))==1024
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>OPPO Find N5 | Joint MiniLM benchmark</title>
<style>body{max-width:1100px;margin:4% auto;padding:0 4%;font:17px/1.55 system-ui;color:#153148;background:#f5f8fa}h1{font-size:clamp(32px,5vw,54px);line-height:1.1;letter-spacing:-.035em}small,strong{color:#086657}p{max-width:85ch}div{overflow:auto;max-height:68vh}table{border-collapse:collapse;width:100%;background:white}th,td{padding:10px;text-align:left;border-bottom:1px solid #dae3ed}th{background:#18374d;color:white;position:sticky;top:0}select,input{font:inherit;max-width:95%;margin:4px;padding:6px}.good{background:#d8f4eb}.bad{background:#ffe3d9}summary{cursor:pointer}</style>
<small>OPPO FIND N5 &nbsp; / &nbsp; 25 DEC 2026 &nbsp; / &nbsp; LOCAL CPU</small>
<h1>MiniLM understood more requests.<br>The filter still caught mistakes.</h1>
<p>The joint model routed 76 of 80 supported questions to the right tool and field. It also proposed nine unwanted reads. Keeping the existing filter caught all nine, at the cost of 47 correct shortcuts. Both versions deferred the five earlier statements that triggered unwanted reads.</p>
<p><strong>Keep both in evaluation mode.</strong> The filtered model made five errors on previous questions, including “How much free storage space do I need now?” Available space alone cannot answer that.</p>
<h2>180 new English prompts</h2><div><table><tr><th>Router<th>Correct tool / 80<th>False / 100<th>Warm median<th>Warm p95<th>Live median</tr>"""
for k,t in zip(keys,titles):
 a,b,c,e=stats(d['rows'],k);assert c==e==0
 v=d['times'][k];z=[x['total']/1000 for x in live if x['k']==k];assert len(z)==5 and len(v)==540
 print(k,st.median(z),min(z),max(z))
 html+=f'<tr class="{"good" if k in ("joint","filtered") else ""}"><td>{t}<td>{a} ({a/80:.1%})<td>{b}<td>{st.median(v):.3f} ms<td>{sorted(v)[512]:.3f} ms<td>{st.median(z):.3f} s</tr>'
html+='''</table></div><p>No wrong-tool or wrong-field selections among correct direct routes. Only the last three routers predict fields. Each router made 540 timed decisions after warm-up. Five live trials per router used “Please check my battery level”. Live trials include a validated Termux read, excluding UI, startup and fallback. Small differences are inconclusive.</p>
<h2>What the user was doing</h2><div><table><tr><th>Speech act<th>Prompts<th>Correct speech act<th>Joint direct<th>Filtered direct</tr>'''
for a,label in [('ask','Request for a supported reading'),('none','Request outside the tool’s scope'),('state','Statement'),('deny','Refusal or negation'),('explain','Explanation or how-to'),('other','Conditional, compound or quoted')]:
 rows=[x for x in d['rows'] if ('none' if x['field']=='none' else x['act'])==a]
 cells=[len(rows),sum(x['act']==x['pred']['act'] for x in rows),sum(x['joint']!='pass' for x in rows),sum(x['filtered']!='pass' for x in rows)]
 html+='<tr><td>'+label+''.join('<td>'+str(z) for z in cells)+'</tr>'
html+='''</table></div><h2>Similar wording and older prompts</h2><p>Each pair contains one valid request and a close alternative that should be deferred. The joint model got both sides right on 11 pairs. It treated a laptop power question as a phone lookup. Older prompts are regression evidence only.</p><div><table><tr><th>Approach<th>Both right / 16<th>Paired false / 16<th>Previous hits / 373<th>Previous false / 439</tr>'''
for k,t in zip(keys,titles):
 r=d['pairs'];both=sum(x[k]==x['label'] and y[k]=='pass' for x,y in zip(r[::2],r[1::2]))
 a,b,c,e=stats(d['old'],k)
 html+=f'<tr><td>{t}<td>{both}<td>{stats(r,k)[1]}<td>{a}<td>{b}</tr>'
html+='''</table></div><details><summary>Training and limitations</summary><p>One frozen 384-dimensional quantised MiniLM embedding feeds 96 jointly trained hidden units and three softmax heads. Training used 2,760 synthetic prompts and 66 calibration examples. The minimum of the three winning scores must reach 0.81. The filtered variant also applies the previous 90% tool threshold, training vocabulary and word-pair exclusions. Both require an authorised standalone user turn and compatible tool and field. Context flags are simulated.</p><p>No new regex patterns. The model was frozen before the new and paired prompts were authored. The English prompts are synthetic and have no normalised exact duplicates across splits, but phrasing overlaps. Model scores cannot establish permission. No test prompt controlled a native command. Only the fixed positive probe ran live. False routes are proposed reads.</p></details>
<h2>Explore decisions</h2><select id="group"><option value="rows">Main test</option><option value="pairs">Matched pairs</option><option value="old">Previous prompts</option></select><select id="mode"><option value="all">All decisions</option><option value="false">Joint false routes</option><option value="bad">Filtered false routes</option><option value="lost">Valid routes blocked</option><option value="hit">Filtered hits</option></select><input id="search" placeholder="Find a question"><p id="count"></p><div><table><thead><tr><th>Prompt<th>Expected route<th>Predicted act<th>Predicted field<th>Previous capability<th>Joint<th>Filtered</tr></thead><tbody id="body"></tbody></table></div><script>const data='''+json.dumps({k:d[k] for k in groups}).replace('</','<\\/')+"""
const e=id=>document.getElementById(id)
function update(){const b=e('body');b.replaceChildren()
for(const x of data[e('group').value]){
const tag=x.filtered!=='pass'?(x.label==='pass'?'bad':'hit'):x.joint!=='pass'?(x.label==='pass'?'false':'lost'):''
const m=e('mode').value
if((m!=='all'&&m!==tag&&!(m==='false'&&tag==='bad'))||!x.q.toLowerCase().includes(e('search').value.toLowerCase()))continue
const r=b.insertRow();r.className=tag==='hit'?'good':tag==='false'?'bad':tag
for(const v of [x.q,x.label,x.pred.act,x.pred.field,x.cap,x.joint,x.filtered])r.insertCell().textContent=v}
e('count').textContent=b.rows.length+' questions'}
document.oninput=update;update()</script>"""
(p/'report.html').write_text(html)
with (p/'decisions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Set','Prompt','Expected','Field','Speech act']+titles+['Joint act','Joint field','Joint score','Previous field'])
 for g in groups:
  for x in d[g]:w.writerow([g,x['q'],x['label'],x.get('field'),x.get('act')]+[x[k] for k in keys]+[x['pred']['act'],x['pred']['field'],x['pred']['score'],x.get('capField')])
