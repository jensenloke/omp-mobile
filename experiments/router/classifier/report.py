from stats import *
from pathlib import Path
from html import escape
import csv
root=Path('classifier')
live=json.loads((root/'live.json').read_text())
assert len(live)==25
names=['Regex','Hybrid','Strict hybrid','TF-IDF 50%','TF-IDF 90%','TF-IDF 98%','MiniLM 50%','MiniLM 90%','MiniLM 97%']
out="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Find N5 • Classifier trials</title>
<style>body{margin:4% auto;max-width:1080px;padding:0 4%;font:17px/1.5 system-ui;background:#f5f7fb;color:#142f42}h1{font-size:clamp(34px,5vw,60px);line-height:1.1}small,b{color:#056455}table{border-collapse:collapse;width:100%;background:white}th,td{padding:9px;text-align:left;border-bottom:1px solid #e0e8ef}th{background:#18384b;color:white;position:sticky;top:0}div{overflow:auto;max-height:68vh}p{max-width:85ch}.hit{background:#dcf5e9}.bad{background:#ffe1d8;color:#932b18}select,input{font:inherit;padding:7px;max-width:95%;margin:4px}</style>
<small>OPPO FIND N5 &nbsp; / &nbsp; 25 DEC 2026 &nbsp; / &nbsp; CPU · TERMUX DEBIAN</small>
<h1>MiniLM recognised more requests.<br>It still missed a “don’t”.</h1>
<p>At the 90% score cutoff MiniLM routed 47 of 79 supported queries correctly. Its one false route among 79 negative prompts was “Don't tell me the free space on my phone”. Even 97% let that through. Keep automatic execution disabled.</p>
<h2>Unseen English questions</h2><p>158 new prompts written after freezing the models. Pass means defer to the agent. A miss costs speed. A false route could cause an unwanted read. All routing tests were dry runs.</p>"""
for key,title in [('rows',''),('old','<h2>Previous 300 questions</h2><p>Regression only. The earlier hybrid was developed with some of these prompts.</p>')]:
 rows=d[key];n=sum(x['label']!='pass' for x in rows)
 out+=title+f'<div><table><tr><th>Approach<th>Battery<th>Storage<th>Correct / {n}<th>False / {len(rows)-n}<th>Wrong tool</tr>'
 for name,k in zip(names,ks):
  a,b,c,e=stats(rows,k)
  out+=f'<tr><td>{name}<td>{a}<td>{b}<td>{a+b} ({(a+b)/n:.0%})<td>{c}<td>{e}</tr>'
 out+='</table></div>'
out+='<h2>Latency on the phone</h2><div><table><tr><th>Router<th>Warm median<th>Warm p95<th>Live total median<th>Live range</tr>'
for k in ['regex','hybrid','strict','tfidf','mini']:
 v=d['times'][k];z=[r['total']/1000 for r in live if r['k']==k];assert len(z)==5
 line=f'<tr><td>{k}<td>{st.median(v):.3f} ms<td>{sorted(v)[int(.95*len(v))]:.3f} ms<td>{st.median(z):.3f} s<td>{min(z):.2f}–{max(z):.2f} s</tr>'
 print(k,st.median(z),min(z),max(z));out+=line
out+="""</table></div><p>474 timed decisions per router after one warm-up pass. Live trials used five rotations of “Please check my battery level” per router, with 90% cutoffs for the two classifiers. Includes Termux response and validation, excludes chat UI, startup and fallback. Five samples cannot establish a reliable end-to-end ranking.</p>
<h2>Inspect the decisions</h2>
<select id="set"><option value="rows">New questions</option><option value="old">Regression</option></select><select id="model">"""+''.join(f'<option value="{k}" {"selected" if k=="mini90" else ""}>{name}</option>' for k,name in zip(ks,names))+"""</select>
<select id="which"><option value="all">All</option><option value="bad">Unwanted or wrong tool</option><option value="hit">Correct direct</option><option value="miss">Missed lookup</option></select><input placeholder="Search wording" id="search"><p id="count"></p><div><table><thead><tr><th>Question<th>Expected<th>Router<th>Regex</tr></thead><tbody id="body"></tbody></table></div>
<h2>How the models were trained</h2><p>Separate synthetic training data (1,359) and calibration (59). No normalised exact overlap with either evaluation set. Similar wording and template families remain possible. Both models use three-way logistic regression. One uses word unigrams and bigrams with TF-IDF. The other uses frozen 384-dimensional INT8 MiniLM embeddings. No encoder fine-tuning. The strictest operating points were selected by minimising calibration errors on direct actions, then maximising hits. The 50% and 90% comparisons were specified before testing. Scores are not validated probabilities of safety.</p>
<script>const data="""+json.dumps({k:d[k] for k in ['rows','old']}).replace('</','<\\/')+"""
const el=id=>document.getElementById(id)
function update(){let t=el('body');t.replaceChildren();for(let x of data[el('set').value]){
 const y=x[el('model').value], tag=y===x.label?(y==='pass'?'pass':'hit'):y==='pass'?'miss':'bad'
 if((el('which').value!=='all'&&el('which').value!==tag)||!x.q.toLowerCase().includes(el('search').value.toLowerCase()))continue
 let r=t.insertRow();r.className=tag;for(let s of [x.q,x.label,y,x.regex])r.insertCell().textContent=s
}el('count').textContent=t.rows.length+(t.rows.length===1?' question':' questions')}
document.oninput=update;update()</script>"""
(root/'report.html').write_text(out)
with open(root/'decisions.csv','w') as f:
 w=csv.writer(f);w.writerow(['set','question','expected']+names)
 for group in ['rows','old']:
  for x in d[group]:w.writerow([group,x['q'],x['label']]+[x[k] for k in ks])
