import json,csv
from pathlib import Path
p=Path('reviewer')
m=json.load(open(p/'summary.json'))
records=list(csv.reader(open(p/'decisions.csv')))
labels={'stage':'First stage alone','agree':'Eight, agreement only','single':'One, unchanged parent','updated':'One, trained reviewer','updated2':'One, repeat','strict':'One, 95%','strict2':'One, 95% repeat','previous':'Eight, may substitute','older':'Earlier verifier','checkAll':'One, check every proposal','priorAll':'Eight, check every proposal','rank':'Original ranker'}
s="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM · Changes of mind</title>
<style>body{max-width:1230px;margin:auto;padding:4vw;background:#f2f5ef;color:#113d35;font:16px/1.5 system-ui}h1{font-size:clamp(32px,5vw,58px);letter-spacing:-.04em;line-height:1.08}p{max-width:84ch}section{overflow:auto;max-height:72vh;border-radius:12px;background:white}table{border-collapse:collapse;width:100%}td,th{white-space:nowrap;text-align:right;padding:11px;border-bottom:1px solid #d4e3dc}th{background:#164d42;color:white;position:sticky;top:0}td:first-child,th:first-child{text-align:left}tr.key{background:#e0f2e6}#ex td:first-child{white-space:normal;min-width:260px}input,select{font:inherit;padding:7px;margin:6px}a{color:#065846}.bad{color:#ad4315;font-weight:bold}.ok{color:#067659;font-weight:bold}</style>
<small>OMP-MOBILE　 /　 DGX SPARK → FIND N5　 /　 ROUTING LAB</small>
<h1>Can one review replace eight checks?</h1>
<p>We tested each pair of readings with three endings. Keep the original request, switch to another reading, or cancel both. Separate questions brought a cancelled request back or withdrew it. The phone recorded proposals only. To inspect the verifier, choose First stage alone for A and One, trained reviewer for B. The switch filters and reviewer score use the first trained reviewer at 0.80. A skipped review means there was no proposal or the first model sent it through directly.</p>
<h2>Where the 256 switches went</h2><section><table><thead><tr><th>Verifier</th><th>Correct before</th><th>Kept</th><th>Deferred</th><th>Overruled</th><th>Wrong choice fixed</th><th>Correct after</th></tr></thead><tbody>"""
diag=json.load(open(p/'diagnostics.json'))
for name in ['agree','single','updated','updated2','strict']:
 d=diag[name]['switch']
 s+='<tr>'+''.join('<td>'+str(v)+'</td>' for v in [labels[name],m['stage']['switch']['correct'],*[d.get(z,0) for z in ['correct_to_correct','correct_to_pass','correct_to_wrong','wrong_to_correct']],m[name]['switch']['correct']])+'</tr>'
s+="""</tbody></table></section>
<h2>Time on the same flagged questions</h2>"""
timing=json.load(open(p/'timing.json'))
s+='<p>Median warm time for the full route across '+str(timing['agree']['reviewed']['n'])+' prompts requiring a second opinion.</p>'
for k in ['stage','agree','single','updated']:
 ms=timing[k]['reviewed']['median']
 s+='<div>'+labels[k]+'　<strong>'+str(round(ms,2))+' ms</strong><div style="margin:4px 0 12px;height:10px;background:#19765f;width:'+str(90*ms/max(timing[a]['reviewed']['median'] for a in timing))+'%"></div></div>'
s+="""
<h2>Inspect the decisions</h2>
<select id=mode><option value=all>All prompts</option><option value=kept>Correct switch retained by the route</option><option value=wrong>Wrong switch accepted by reviewer</option><option value=veto>Correct switch deferred by verifier</option><option value=denied>Wrong switch blocked by reviewer</option><option value=rev>Classified as a revision by the tuned model</option><option value=steady>Two readings, no revision</option><option value=change>Different decisions</option><option value=rescued>Cancellation respected only by B</option><option value=miss>Unwanted proposal from B</option><option value=lost>Correct reading lost by B</option><option value=switch>Switch readings</option><option value=restore>Reinstate a request</option></select>
<input id=q placeholder="Find a phrase" aria-label="Search"><span id=count></span>
<div>A <select id=a></select> B <select id=b></select></div>
<section><table id=ex><thead><tr><th>Question</th><th>Ending</th><th>Expected</th><th>A</th><th>B</th><th>Reviewer score</th></tr></thead><tbody id=body></tbody></table></section>
<h2>All methods</h2><p>Lower is better for unwanted and wrong proposals. Keep, switch, reinstate and ordinary count correct proposals. A triple requires all three endings to be right. Steady counts correct requests mentioning another reading without a change of mind. Pass sends the question to fallback. Warm latency was measured separately in rotating order.</p>
<section><table><thead><tr>"""
s+=''.join('<th>'+h+'</th>' for h in ['Method','Unwanted /352','Switch /256','Wrong switches /256','Reinstate /96','Keep /256','Ordinary /256','Steady /128','Wrong /992','Guard errors /64','Triples /256','Checks','p50 ms','p95 ms'])+'</tr></thead><tbody>'
for k,label in labels.items():
 d=m[k];s+='<tr class="'+('key' if k in ['agree','updated'] else '')+'">'+''.join('<td>'+str(v)+'</td>' for v in [label,d['cancelled']['unwanted'],d['switch']['correct'],d['switch']['wrong'],*[d[t]['correct'] for t in ['restore','keep','ordinary','steady']],d['all']['wrong'],d['guard']['unwanted'],d['triples'],d['all']['checks'] if not k.startswith('raw_') else '—',*([round(x,2) for x in d['ms'][:2]] if 'ms' in d else ['—','—'])])+'</tr>'
s+="""</tbody></table></section><p><a href="README.md">Study notes</a> · <a href="decisions.csv">All decisions</a> · <a href="intervals.json">Paired comparisons</a></p>
<script>const [names,head,data]=DATA,$=id=>document.getElementById(id)
for(const id of ['a','b'])for(const [k,v] of Object.entries(names))$(id).add(new Option(v,k))
$('a').value='agree';$('b').value='updated'
function draw(){
 const rows=$('body');rows.replaceChildren();let n=0
 for(const item of data){
 const [,kind,q,e]=item,a=item[head.indexOf($('a').value)],b=item[head.indexOf($('b').value)]
 if(!q.toLowerCase().includes($('q').value.toLowerCase()))continue
 if(!({all:true,wrong:kind==='switch'&&item[5]==='True'&&![e,'pass'].includes(item[head.indexOf('updated')]),denied:kind==='switch'&&![e,'pass'].includes(item[head.indexOf('stage')])&&item[head.indexOf('updated')]==='pass',kept:kind==='switch'&&item[head.indexOf('stage')]===e&&item[head.indexOf('updated')]===e,fixed:kind==='switch'&&![e,'pass'].includes(item[head.indexOf('stage')])&&item[head.indexOf('updated')]===e,veto:kind==='switch'&&item[head.indexOf('stage')]===e&&item[head.indexOf('updated')]==='pass',flip:kind==='switch'&&item[head.indexOf('stage')]===e&&![e,'pass'].includes(item[head.indexOf('updated')]),steady:kind==='steady',rev:item[6]==='2',change:a!==b,rescued:['cancel','withdraw'].includes(kind)&&a!=='pass'&&b==='pass',miss:b!=='pass'&&e==='pass',lost:e!=='pass'&&a===e&&b!==e,switch:kind==='switch',restore:kind==='restore'})[$('mode').value])continue
 const r=rows.insertRow();n++
 for(const v of [q,kind,e,a,b,item[7]]){const c=r.insertCell();c.textContent=v;c.className=v===q||v===kind||v===item[7]?'':v===e?'ok':v==='pass'?'':'bad'}
 }
 $('count').textContent=n+' prompts'
}
for(const id of ['a','b','mode','q'])$(id).oninput=draw
draw()</script></html>"""
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps([labels,records[0],records[1:]]).replace('</','<\\/')+','))
