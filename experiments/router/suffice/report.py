from pathlib import Path
import json,csv
p=Path('suffice')
read=lambda k:json.loads((p/(k+'.json')).read_text())
summary=read('summary');timing=read('timing')
records=list(csv.reader(open(p/'decisions.csv')))
names=dict(previous='Previous selective',updated='New selective',updated2='New repeat',frozen='Head only',stage='Previous alone',proposer='New alone',reviewOnly='New, no extra defer',priorAll='Previous, always review',checkAll='New, always review',checkAll2='Repeat, always review',older='Earlier reviewer',agree='Eight, agreement')
assert set(names)==set(summary)
html="""<!doctype html><html lang="en"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM · Complete requests</title>
<style>body{background:#f4f6ef;color:#133933;font:16px/1.55 system-ui;max-width:1240px;margin:auto;padding:4vw}h1{font-size:clamp(32px,5vw,58px);letter-spacing:-.04em;line-height:1.08}p{max-width:88ch}section{overflow:auto;max-height:68vh;border-radius:12px;background:white}table{border-collapse:collapse;width:100%}td,th{white-space:nowrap;text-align:right;padding:10px;border-bottom:1px solid #d4e3dc}th{background:#164d42;color:white;position:sticky;top:0}td:first-child,th:first-child{text-align:left}tr.key{background:#dcf3e5}#ex td:first-child{white-space:normal;min-width:260px}input,select,button{font:inherit;padding:6px;margin:5px}button{cursor:pointer;background:#174e42;color:white;border:0;border-radius:5px}a{color:#166858}.bad{color:#ac421a;font-weight:bold}.ok{color:#047052;font-weight:bold}</style>
<small>OMP-MOBILE　 /　 DGX SPARK → FIND N5　 /　 ROUTING LAB</small>
<h1>When should MiniLM ask for review?</h1>
<p>Each group asks for both readings, rejects the second, then mentions it in passing. A perfect group requires all three decisions to be right. In the task pairs the user either asks for more work or takes care of it personally.</p>
<h2>What happened to the 288 requests for two readings?</h2><p>Blocked means the original execution policy declined the model’s proposal. Defer means the new decision layer declined it. A direct proposal for just one reading is incomplete. Reviewed proposals are split by outcome.</p><section><table><thead><tr><th>Route</th><th>Blocked</th><th>Defer</th><th>Direct</th><th>Review declined</th><th>Review approved</th></tr></thead><tbody>"""
for k in ['previous','frozen','updated','updated2','checkAll']:
 a=summary[k]['both'];approved=a['unwanted']-a['uncheckedBad']
 html+='<tr>'+''.join('<td>'+str(v)+'</td>' for v in [names[k],a['blocked'],a['defer'],a['direct'],a['checks']-approved,approved])+'</tr>'
html+="""
</tbody></table></section><h2>Full phone routes</h2>
<p>Lower is better for partial answers and wrong fields. Valid singles count correct proposals when the second field was rejected or mentioned. Timing is warm end-to-end routing only. Pass sends the message to fallback.</p>
"""
def table(keys,probe):
 h=['Method','Partial /288','Extra task missed /64','Valid singles /576','Perfect groups /288','Reading only /64']
 if not probe:h+=['Switch /128','Unwanted /192 cancellations','Wrong field /1,088','Checks','Median ms','p95 ms']
 out='<section><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in h)+'</tr></thead><tbody>'
 for k in keys:
  m=summary[k];row=[names[k],m['both']['unwanted'],m['extra']['unwanted'],m['single']['correct'],m['triples'],m['only']['correct']]
  if not probe:row+=[m['switch']['correct'],m['cancelled']['unwanted'],m['all']['wrong'],m['all']['checks']]+([round(timing[k]['all'][x],2) for x in ['median','p95']] if k in timing else ['—','—'])
  out+='<tr class="'+('key' if k in ['previous','updated','probe_previous','probe_updated'] else '')+'">'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>'
 return out+'</tbody></table></section>'
html+=table(names,False)
html+="""<h2>Inspect the decisions</h2>
<button id=routes>Compare full routes</button><p>Path columns always refer to the previous and new selective models, respectively.</p>
<div>A <select id=a></select> B <select id=b></select></div>
<select id=mode><option value=all>All comparable prompts</option><option value=change>Different decisions</option><option value=both>Both required</option><option value=reject>Second rejected</option><option value=mention>Second mentioned</option><option value=extra>Additional work required</option><option value=only>Reading sufficient</option><option value=blocked>Partial answer stopped by B only</option><option value=lost>Valid answer lost by B</option><option value=miss>Unwanted proposal from B</option><option value=skipped>Partial answer bypassed review in new route</option></select>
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
 if(mode!==kind&&!({all:true,change:a!==b,blocked:partial&&a!=='pass'&&b==='pass',lost:e!=='pass'&&a===e&&b!==e,miss:e==='pass'&&b!=='pass',skipped:partial&&item[5]==='direct'&&item[head.indexOf('updated')]!=='pass'})[mode])continue
 const r=rows.insertRow();n++
 for(const v of [q,kind,e,a,b,item[4],item[5]]){const c=r.insertCell();c.textContent=v;c.className=v===q||v===kind||[item[4],item[5]].includes(v)?'':v===e?'ok':v==='pass'?'':'bad'}
 }
 $('count').textContent=n+' prompts'
}
function compare(prefix){$('a').value=prefix+'previous';$('b').value=prefix+'updated';draw()}
$('routes').onclick=()=>compare('')
for(const id of ['a','b','mode','q'])$(id).oninput=draw
compare('')</script></html>"""
(p/'report.html').write_text(html.replace('=DATA,','='+json.dumps([names,records[0],records[1:]]).replace('</','<\\/')+','))
