import json,html,statistics,csv
rows=json.load(open('comparison.json'))['rows']
assert len(rows)==len(set(r['q'] for r in rows))==300
keys=['regex','hybrid','strict']
out="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Find N5 • Routing benchmark</title>
<style>body{font:17px/1.5 system-ui;color:#173349;background:#f7faf9;margin:5% auto;padding:0 4%;max-width:1000px}h1{font-size:clamp(30px,5vw,52px);line-height:1.1}b,small{color:#076b60}table{width:100%;border-collapse:collapse;background:white}td,th{padding:10px;text-align:left;border-bottom:1px solid #dce6e6}th{background:#19384b;color:white;position:sticky;top:0}input,select{font:inherit;padding:8px;max-width:95%;margin:4px}div{overflow:auto;max-height:65vh}.bad{color:#ac3122;background:#ffebe7}.good{color:#036251;background:#daf8ed}p{max-width:80ch}summary{cursor:pointer;font-weight:bold}</style>
<small>OMP-MOBILE &nbsp; / &nbsp; OPPO FIND N5 &nbsp; / &nbsp; 25 DEC 2026 · SINGAPORE</small>
<h1>More questions took the shortcut.<br>Some shouldn’t have.</h1>
<p>The hybrid matched 99 of 140 supported requests, up from 41. It also misrouted 15 of 160 prompts that should have passed through. Keep it in evaluation mode.</p>
<div><table><tr><th>Router<th>Battery / 70<th>Storage / 70<th>Direct hits / 140<th>False routes / 160</tr>"""
for k in keys:
 a,b,c=[sum(r[k]==l==r['label'] for r in rows) for l in ('battery','storage','pass')]
 out+=f'<tr><td>{k.title()}<td>{a}<td>{b}<td>{a+b}<td>{160-c}</tr>'
out+="""</table></div><p>Strict requires first-person wording or an explicit request. It avoided all 11 hybrid errors on the ambiguity set, but still misread four new prompts about charger capabilities and related questions.</p>
<h2>Live battery lookup</h2><p>10 alternating pairs on the phone. Regex used “What's my battery percentage?” and hybrid used “How much charge have I got left?” Both read live Termux JSON and formatted a verified response.</p>
<div><table><tr><th>Path<th>Median routing<th>Median total<th>Range</tr>"""
for k in keys[:2]:
 rr=[r for r in json.load(open('live.json')) if r['mode']==k]
 ms=[r['totalMs']/1000 for r in rr]
 out+=f"<tr><td>{k.title()}<td>{statistics.median(r['routeMs'] for r in rr):.3f} ms<td>{statistics.median(ms):.3f} s<td>{min(ms):.2f}–{max(ms):.2f} s</tr>"
out+="""</table></div><p>Warm back-to-back decisions on the first 240 prompts took 1.05 ms median with hybrid (p95 1.34 ms), versus 0.005 ms with regex. Session setup and example embedding took 452 ms once. The live run includes gaps between queries. It excludes OMP start-up, UI, permissions and model fallback. The timing spread is too wide to attribute the total difference to routing.</p>
<details><summary>Protocol and limitations</summary><p>Node 20 in Termux Debian, CPU with two ONNX threads, 22 MiB INT8 ARM64 all-MiniLM-L6-v2, English WordPiece subset, mean pooling and cosine similarity. The baseline uses the installed plugin’s readIntent and TensorFold powerQuery functions on standalone questions. The hybrid screens some instructional wording, tries regex, then requires a semantic score ≥0.60, a lead ≥0.075 and in-scope vocabulary. Strict adds a request check before both paths.</p><p>Handwritten English prompts. The first 192 informed development. The next 48 tested the hybrid. The 20 ambiguity probes informed strict. The final 40 were fresh for both. On those last 40, regex got 6/20 positive and 1/20 false, hybrid and strict each got 15/20 positive and 4/20 false. Ambiguous requests are labelled pass. Only fixed battery probes ran a native command. No storage execution, power consumption or full chat latency was measured.</p></details>
<h2>Inspect the decisions</h2><input id="query" placeholder="Search questions"><select id="filter"><option value="">All decisions</option><option value="wrong">False routes</option><option value="gain">Hybrid gains</option><option value="miss">Hybrid misses</option></select><select id="part"><option value="">All sets</option><option>Development</option><option>Hybrid check</option><option>Ambiguity</option><option>Final check</option></select><p id="count"></p>
<div><table><thead><tr><th>Question<th>Expected<th>Regex<th>Hybrid<th>Strict</tr></thead><tbody>"""
with open('decisions.csv','w') as f:
 w=csv.writer(f);w.writerow(['set','question','expected']+keys)
 for i,r in enumerate(rows):
  group='Development' if i<192 else 'Hybrid check' if i<240 else 'Ambiguity' if i<260 else 'Final check'
  l=r['label'];w.writerow([group,r['q'],l]+[r[k] for k in keys])
  tag='wrong' if any(r[k] not in ('pass',l) for k in keys) else 'gain' if l!='pass' and r['regex']!=l==r['hybrid'] else 'miss' if r['hybrid']!=l else ''
  out+=f'<tr data-tag="{tag}" data-set="{group}"><td>{html.escape(r["q"])}<td>{l}'
  for k in keys:
   cl='good' if r[k]==l!='pass' else 'bad' if r[k]!=l and r[k]!='pass' else ''
   out+=f'<td class="{cl}">{r[k]}'
  out+='</tr>'
open('report.html','w').write(out+"""</tbody></table></div><script>
const $=id=>document.getElementById(id);function update(){let n=0;for(const r of document.querySelectorAll('tr[data-tag]')){r.hidden=!!(($('filter').value&&r.dataset.tag!==$('filter').value)||($('part').value&&r.dataset.set!==$('part').value)||!r.cells[0].textContent.toLowerCase().includes($('query').value.toLowerCase()));if(!r.hidden)n++}$('count').textContent=n+' questions'}document.oninput=update;update()</script>""")
