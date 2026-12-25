from pathlib import Path
import json,csv
p=Path('cascade')
m=json.load(open(p/'summary.json'));examples=list(csv.reader(open(p/'decisions.csv')))
keys=list(m)
labels=['Ranker only','Always verify','Verify approved','Verify flagged','Defer flagged']
s="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM · Selective verification</title>
<style>body{max-width:1180px;margin:auto;padding:4vw;background:#f4f5ef;color:#143a31;font:16px/1.55 system-ui}h1{font-size:clamp(28px,5vw,58px);letter-spacing:-.04em;line-height:1.05}p{max-width:84ch}section{overflow:auto;max-height:70vh;border-radius:12px;background:white}table{border-collapse:collapse;width:100%}td,th{white-space:nowrap;text-align:right;padding:10px;border-bottom:1px solid #d4e3dc}th{background:#164d42;color:white;position:sticky;top:0}td:first-child,th:first-child{text-align:left}tbody tr:nth-child(4){background:#e4f0e8}#ex td:first-child{white-space:normal;min-width:260px}button,input,select{font:inherit;padding:7px;margin:6px}a{color:#065846}.bad{color:#a23c15;font-weight:bold}.ok{color:#067659;font-weight:bold}</style>
<small>OMP-MOBILE　 /　 FIND N5　 /　 ROUTING LAB</small>
<h1>When should the phone double-check?</h1>
<p>Every method gets the same 1,696 new questions. The ranker proposes a reading or passes to the assistant. A learned classifier flags likely two-reading requests. Verification checks the proposed tool against all eight candidates. Deferring a flagged proposal skips that extra inference.</p>
<section><table><thead><tr>"""
s+=''.join('<th>'+v+'</th>' for v in ['Method','Simple /256','Two readings /768','Wrong /768','Unwanted /384','Trials /384','Checks','p50 ms','p95 ms','Mean ms'])+'</tr></thead><tbody>'
for k,label in zip(keys,labels):
 v=m[k];a=v['all']
 s+='<tr>'+''.join('<td>'+str(x)+'</td>' for x in [label,v['simple']['correct'],v['competing']['correct'],v['competing']['wrong'],v['neither']['unwanted'],v['trials'],a['calls'],*[round(a[j],2) for j in ['median','p95','mean']]])+'</tr>'
s+="""</tbody></table></section>
<p>Simple and two-reading columns count correct proposals. Each trial requires both requests and the deferral to be right. Times include routing only. Checks count calls to the expensive verifier. See <a href="README.md">study notes</a>, <a href="summary.json">all counts</a> and <a href="decisions.csv">individual decisions</a>.</p>
<h2>Explore decisions</h2>
<select id=mode><option value=all>All questions</option><option value=change>Selective changed the ranker</option><option value=skip>Selective differed from always</option><option value=called>Verifier called by selective</option><option value=error>Selective made an incorrect proposal</option></select>
<input id=q placeholder="Find a phrase" aria-label="Search"><span id=count></span>
<section><table id=ex><thead><tr><th>Question</th><th>Expected</th><th>Ranker</th><th>Always</th><th>Selective</th><th>Defer flagged</th></tr></thead><tbody id=body></tbody></table></section>
<script>const data=DATA,$=id=>document.getElementById(id)
function draw(){
 const rows=$('body');rows.replaceChildren();let n=0
 for(const [,,q,e,check,rank,always,,select,veto] of data){
 if(!q.toLowerCase().includes($('q').value.toLowerCase()))continue
 if(!({all:true,change:select!==rank,skip:select!==always,called:check==='True',error:select!=='pass'&&select!==e})[$('mode').value])continue
 const r=rows.insertRow();n++
 for(const v of [q,e,rank,always,select,veto]){const c=r.insertCell();c.textContent=v;c.className=v===q||v==='pass'?'':v===e?'ok':'bad'}
 }
 $('count').textContent=n+' prompts'
}
$('q').oninput=$('mode').onchange=draw;draw()</script></html>"""
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps(examples[1:]).replace('</','<\\/')+','))
