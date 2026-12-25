from pathlib import Path
import json,csv
import sys
local='--local' in sys.argv
p=Path('active/local' if local else 'active')
read=lambda k:json.loads((p/(k+'.json')).read_text())
summary=read('summary');timing=read('timing')
records=list(csv.reader(open(p/'decisions.csv')))
names=dict(previous='Previous pair',firstOnly='New proposer only',secondOnly='New reviewer only',updated='Both new',updated2='Both new, repeat',stage='Old proposer alone',proposer='New proposer alone',priorAll='Previous pair, always review',checkAll='Both new, always review',checkAll2='Always review, repeat',older='Earlier selective',agree='Eight-way agreement')
assert set(names)==set(summary)
html="""<!doctype html><html lang="en"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM · Final instructions</title>
<style>body{background:#f4f6ef;color:#133933;font:16px/1.55 system-ui;max-width:1240px;margin:auto;padding:4vw}h1{font-size:clamp(32px,5vw,58px);letter-spacing:-.04em;line-height:1.08}p{max-width:88ch}section{overflow:auto;max-height:68vh;border-radius:12px;background:white}table{border-collapse:collapse;width:100%}td,th{white-space:nowrap;text-align:right;padding:10px;border-bottom:1px solid #d4e3dc}th{background:#164d42;color:white;position:sticky;top:0}td:first-child,th:first-child{text-align:left}tr.key{background:#dcf3e5}#ex td:first-child{white-space:normal;min-width:260px}input,select,button{font:inherit;padding:6px;margin:5px}button{cursor:pointer;background:#174e42;color:white;border:0;border-radius:5px}a{color:#166858}.bad{color:#ac421a;font-weight:bold}.ok{color:#047052;font-weight:bold}</style>
<small>OMP-MOBILE　 /　 DGX SPARK → FIND N5　 /　 ROUTING LAB</small>
<h1>What is the final request?</h1>
<p>Each opening has three endings. Keep the first reading, switch to the other reading or cancel both. A perfect group gets all three right. Paired messages also test reinstating a single reading or cancelling it.</p>
<h2>What happened to the 448 cancellations?</h2><p>Blocked means the execution policy declined a proposal. Defer means the decision layer stopped it. Direct and review approved are mistakes on these prompts.</p><section><table><thead><tr><th>Route</th><th>Blocked</th><th>Defer</th><th>Direct</th><th>Review declined</th><th>Review approved</th></tr></thead><tbody>"""
for k in ['previous','firstOnly','secondOnly','updated','updated2','checkAll']:
 a=summary[k]['cancelled'];approved=a['unwanted']-a['uncheckedBad']
 html+='<tr>'+''.join('<td>'+str(v)+'</td>' for v in [names[k],a['blocked'],a['defer'],a['direct'],a['checks']-approved,approved])+'</tr>'
html+="""
</tbody></table></section><h2>All routes</h2>
<p>Lower is better for cancellations acted on, partial answers and wrong fields. Switch, restore and keep count correct answers. Timing is warm end-to-end routing only. Pass sends the message to fallback.</p>
"""
def table(keys,probe):
 h=['Method','Acted on /448','Switch /320','Restore /128','Keep /320','Perfect groups /320','Perfect pairs /128','Partial /192','Ordinary /128','Wrong field /1,344','Checks','Median ms','p95 ms']
 out='<section><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in h)+'</tr></thead><tbody>'
 for k in keys:
  m=summary[k];row=[names[k],m['cancelled']['unwanted'],m['switch']['correct'],m['restore']['correct'],m['keep']['correct'],m['endings'],m['pairs'],m['both']['unwanted'],m['ordinary']['correct'],m['all']['wrong'],m['all']['checks']]+([round(timing[k]['all'][x],2) for x in ['median','p95']] if k in timing else ['—','—'])
  out+='<tr class="'+('key' if k in ['previous','updated','probe_previous','probe_updated'] else '')+'">'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>'
 return out+'</tbody></table></section>'
html+=table(names,False)
if not local:
 tools=read('tools')
 html+="""<h2>Did it choose the right tool?</h2>
 <p>Battery and storage tools each return several readings. A correct tool can still give the wrong field. The regex and TF-IDF baselines choose a tool only. Their timings cover the full input list in a separate run. MiniLM timings cover 320 warmed prompts in rotating order. Neither includes running a tool or invoking fallback.</p>
 <section><table><thead><tr><th>Route</th><th>Right tool /1,344</th><th>Acted after cancellation /448</th><th>Acted on guards /64</th><th>Median ms</th></tr></thead><tbody>"""
 for k,title in [('regex','Existing regex'),('tfidf','TF-IDF'),('previous',names['previous']),('updated',names['updated']),('updated2',names['updated2'])]:
  a=tools[k]
  ms=a.get('medianMs') if k not in timing else timing[k]['all']['median']
  row=[title,a['ordinary']['rightTool']+a['remaining']['rightTool'],a['cancelled']['proposed'],a['guard']['proposed'],'—' if ms is None else format(ms,'.4g')]
  html+='<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>'
 html+='</tbody></table></section>'
html+="""<h2>Inspect the decisions</h2>
<button id=routes>Compare full routes</button><p>Path columns always refer to the previous and new selective models, respectively.</p>
<div>A <select id=a></select> B <select id=b></select></div>
<select id=mode><option value=all>All comparable prompts</option><option value=cancel>Cancel two readings</option><option value=withdraw>Withdraw one</option><option value=switch>Switch</option><option value=keep>Keep</option><option value=restore>Reinstate</option><option value=rescue>Cancellation stopped only by B</option><option value=change>Different decisions</option><option value=both>Both required</option><option value=reject>Second rejected</option><option value=mention>Second mentioned</option><option value=extra>Additional work required</option><option value=only>Reading sufficient</option><option value=blocked>Partial answer stopped by B only</option><option value=lost>Valid answer lost by B</option><option value=miss>Unwanted proposal from B</option><option value=skipped>Partial answer bypassed review in new route</option></select>
<input id=q placeholder="Find a phrase" aria-label="Search"><span id=count></span>
<section><table id=ex><thead><tr><th>Question</th><th>Kind</th><th>Expected</th><th>A</th><th>B</th><th>Old path</th><th>New path</th></tr></thead><tbody id=body></tbody></table></section>
<p><a href="README.md">Study notes</a> · <a href="decisions.csv">Decision data</a> · <a href="intervals.json">Paired differences</a></p>
<script>const [names,head,data]=DATA,$=id=>document.getElementById(id)
for(const id of ['a','b'])for(const [k,v] of Object.entries(names))$(id).add(new Option(v,k))
function draw(){
 const rows=$('body');rows.replaceChildren();let n=0
 for(const item of data){
 const [,kind,q,e]=item,a=item[head.indexOf($('a').value)],b=item[head.indexOf($('b').value)],mode=$('mode').value
 if(!a||!b||!q.toLowerCase().includes($('q').value.toLowerCase()))continue
 const partial=['both','extra'].includes(kind)
 if(mode!==kind&&!({all:true,rescue:['cancel','withdraw'].includes(kind)&&a!=='pass'&&b==='pass',change:a!==b,blocked:partial&&a!=='pass'&&b==='pass',lost:e!=='pass'&&a===e&&b!==e,miss:e==='pass'&&b!=='pass',skipped:partial&&item[5]==='direct'&&item[head.indexOf('updated')]!=='pass'})[mode])continue
 const r=rows.insertRow();n++
 for(const v of [q,kind,e,a,b,item[4],item[5]]){const c=r.insertCell();c.textContent=v;c.className=v===q||v===kind||[item[4],item[5]].includes(v)?'':v===e?'ok':v==='pass'?'':'bad'}
 }
 $('count').textContent=n+' prompts'
}
function compare(prefix){$('a').value=prefix+'previous';$('b').value=prefix+'updated';draw()}
$('routes').onclick=()=>compare('')
for(const id of ['a','b','mode','q'])$(id).oninput=draw
compare('')</script></html>"""
if local:html=html.replace('FIND N5','MAC ONLY · PHONE RUN PENDING').replace('href="README.md','href="../README.md')
(p/'report.html').write_text(html.replace('=DATA,','='+json.dumps([names,records[0],records[1:]]).replace('</','<\\/')+','))
