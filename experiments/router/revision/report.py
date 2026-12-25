import json,csv
from pathlib import Path
p=Path('revision')
m=json.load(open(p/'summary.json'))
records=list(csv.reader(open(p/'decisions.csv')))
labels={'rank':'Original first stage','earlierGate':'Earlier gate, current verifier','previous':'Previous two-stage','frozen':'New head only','approved':'Old, verify all approvals','stage':'Tuned first stage','stage2':'Tuned first stage, repeat','updated':'Tuned two-stage','updated2':'Tuned two-stage, repeat','checkAll':'Tuned, verify all approvals','checkAll2':'Tuned, verify all, repeat'}
s="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM · Changes of mind</title>
<style>body{max-width:1230px;margin:auto;padding:4vw;background:#f2f5ef;color:#113d35;font:16px/1.5 system-ui}h1{font-size:clamp(32px,5vw,58px);letter-spacing:-.04em;line-height:1.08}p{max-width:84ch}section{overflow:auto;max-height:72vh;border-radius:12px;background:white}table{border-collapse:collapse;width:100%}td,th{white-space:nowrap;text-align:right;padding:11px;border-bottom:1px solid #d4e3dc}th{background:#164d42;color:white;position:sticky;top:0}td:first-child,th:first-child{text-align:left}tr.key{background:#e0f2e6}#ex td:first-child{white-space:normal;min-width:260px}input,select{font:inherit;padding:7px;margin:6px}a{color:#065846}.bad{color:#ad4315;font-weight:bold}.ok{color:#067659;font-weight:bold}</style>
<small>OMP-MOBILE　 /　 DGX SPARK → FIND N5　 /　 ROUTING LAB</small>
<h1>Can MiniLM spot a change of mind?</h1>
<p>We tested each pair of readings with three endings. Keep the original request, switch to another reading, or cancel both. Separate questions brought a cancelled request back or withdrew it. The phone recorded proposals only. To inspect the verifier, choose Tuned first stage for A and Tuned two-stage for B. The switch and revision diagnostics always use the first tuned seed.</p>
<h2>Inspect the decisions</h2>
<select id=mode><option value=all>All prompts</option><option value=veto>Correct switch deferred by verifier</option><option value=flip>Correct switch changed to wrong reading</option><option value=rev>Classified as a revision by the tuned model</option><option value=steady>Two readings, no revision</option><option value=change>Different decisions</option><option value=rescued>Cancellation respected only by B</option><option value=miss>Unwanted proposal from B</option><option value=lost>Correct reading lost by B</option><option value=switch>Switch readings</option><option value=restore>Reinstate a request</option></select>
<input id=q placeholder="Find a phrase" aria-label="Search"><span id=count></span>
<div>A <select id=a></select> B <select id=b></select></div>
<section><table id=ex><thead><tr><th>Question</th><th>Ending</th><th>Expected</th><th>A</th><th>B</th></tr></thead><tbody id=body></tbody></table></section>
<h2>All methods</h2><p>Lower is better for unwanted and wrong proposals. Keep, switch, reinstate and ordinary count correct proposals. A triple requires all three endings to be right. Steady counts correct requests mentioning another reading without a change of mind. Pass sends the question to fallback. Warm latency was measured separately in rotating order.</p>
<section><table><thead><tr>"""
s+=''.join('<th>'+h+'</th>' for h in ['Method','Unwanted /352','Switch /256','Reinstate /96','Keep /256','Ordinary /256','Steady /128','Wrong /992','Guard errors /64','Triples /256','Checks','p50 ms','p95 ms'])+'</tr></thead><tbody>'
for k,label in labels.items():
 d=m[k];s+='<tr class="'+('key' if k in ['previous','updated'] else '')+'">'+''.join('<td>'+str(v)+'</td>' for v in [label,d['cancelled']['unwanted'],*[d[t]['correct'] for t in ['switch','restore','keep','ordinary','steady']],d['all']['wrong'],d['guard']['unwanted'],d['triples'],d['all']['checks'] if not k.startswith('raw_') else '—',*([round(x,2) for x in d['ms'][:2]] if 'ms' in d else ['—','—'])])+'</tr>'
s+="""</tbody></table></section><p><a href="README.md">Study notes</a> · <a href="decisions.csv">All decisions</a> · <a href="intervals.json">Paired comparisons</a></p>
<script>const [names,head,data]=DATA,$=id=>document.getElementById(id)
for(const id of ['a','b'])for(const [k,v] of Object.entries(names))$(id).add(new Option(v,k))
$('a').value='previous';$('b').value='updated'
function draw(){
 const rows=$('body');rows.replaceChildren();let n=0
 for(const item of data){
 const [,kind,q,e]=item,a=item[head.indexOf($('a').value)],b=item[head.indexOf($('b').value)]
 if(!q.toLowerCase().includes($('q').value.toLowerCase()))continue
 if(!({all:true,veto:kind==='switch'&&item[head.indexOf('stage')]===e&&item[head.indexOf('updated')]==='pass',flip:kind==='switch'&&item[head.indexOf('stage')]===e&&![e,'pass'].includes(item[head.indexOf('updated')]),steady:kind==='steady',rev:item[6]==='True',change:a!==b,rescued:['cancel','withdraw'].includes(kind)&&a!=='pass'&&b==='pass',miss:b!=='pass'&&e==='pass',lost:e!=='pass'&&a===e&&b!==e,switch:kind==='switch',restore:kind==='restore'})[$('mode').value])continue
 const r=rows.insertRow();n++
 for(const v of [q,kind,e,a,b]){const c=r.insertCell();c.textContent=v;c.className=v===q||v===kind?'':v===e?'ok':v==='pass'?'':'bad'}
 }
 $('count').textContent=n+' prompts'
}
for(const id of ['a','b','mode','q'])$(id).oninput=draw
draw()</script></html>"""
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps([labels,records[0],records[1:]]).replace('</','<\\/')+','))
