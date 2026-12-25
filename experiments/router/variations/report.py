from pathlib import Path
import json
p=Path('variations')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('labels');C=read('choices');M=read('summary')
def row(vals,tag='td',highlight=False):
 return ('<tr class=highlight>' if highlight else '<tr>')+''.join('<'+tag+'>'+str(x)+'</'+tag+'>' for x in vals)+'</tr>'
def table(header,rows):return '<div class=box><table><thead>'+row(header.split('|'),'th')+'</thead><tbody>'+''.join(rows)+'</tbody></table></div>'
order=['div4','cost4','prior','contrast']+[k for k in M if k not in ['div4','cost4','prior','contrast']]
overall=table('Approach|Correct /495|Wrong reading /495|Unwanted /510|All four right /112|Median ms|95th ms|99th ms',[row([k,M[k]['hit'],M[k]['wrong'],M[k]['false'],M[k]['consistent'],*[round(t,3) for t in M[k]['lat']]],highlight=k in ['cost4','div4']) for k in order])
styles=table('Approach|Direct /126|Typo /128|Speech /128|Brief /113|Multiple /128|Other device /128|Past /126|Instructions /128',[row([k,*M[k]['rates']],highlight=k in ['cost4','div4']) for k in order])
s='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>OMP · Wording stress test</title>
<style>body{margin:auto;max-width:1180px;padding:3vw;background:#f4f6f2;color:#142e2b;font:16px/1.55 system-ui}h1{font-size:clamp(36px,5vw,62px);line-height:1.06;letter-spacing:-.045em;margin:20px 0}h2{margin-top:34px}small,b,a{color:#056659}.box{background:white;border:1px solid #d1ded6;border-radius:14px;padding:12px;overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{padding:8px;white-space:nowrap;text-align:right;border-bottom:1px solid #e5ece8}td:first-child,th:first-child{text-align:left}th{background:#174b40;color:white}tr.highlight{background:#daf3e6;font-weight:650}tr:hover{background:#fff0c5}p{max-width:85ch}select,button{background:white;color:#174b40;border:1px solid #9cafa5;padding:7px;font:inherit;border-radius:6px}#details td:nth-child(2){white-space:normal;text-align:left;min-width:235px}#details th:nth-child(2){text-align:left}.bad{color:#ae381b}.good{color:#066b4d}</style>
<small>OMP-MOBILE　 /　 OPPO FIND N5　 /　 GENERATED TESTS</small>
<h1>Same request, different words</h1>
<p>Div4 correctly routed 206 of 495 single requests. It proposed a read for 83 of 510 questions that should have gone to the full assistant. Asking for two readings accounted for 59 of those 83 mistakes.</p>
<h2>What if just one letter is missing?</h2><p>In a separate follow-up on the same 126 direct prompts, dropping a single letter in a key word cut correct decisions from 78 to 35 for Div4 and 50 to 20 for Cost4. Div4 lost 44 previously correct decisions and gained one. Cost4 lost 35 and gained five. This check preserves punctuation and case. <a href="one-letter.csv">Compare the pairs</a>.</p><h2>Try a wording family</h2>
<label>Approach <select id=model></select></label> <label>Family <select id=family></select></label> <button id=next>Next family →</button>
<p>Each row shows a recorded phone decision. “Pass” sends the question to the full assistant. The test never ran the proposed actions.</p>
<div class=box><table id=details><thead><tr><th>Variation</th><th>Prompt</th><th>Expected</th><th>Decision</th><th>Result</th></tr></thead><tbody id=body></tbody></table></div>
<h2>Frozen comparison</h2><p>The 112 complete families each have four ways to request the same reading. All four must succeed for a consistency point. Older approaches that only pick a tool have an easier test. Times cover routing alone.</p>OVERALL
<h2>Where wording matters</h2>
<p>The first four columns count correct proposals, where higher is better. The last four count unwanted proposals, where lower is better.</p>STYLES
<h2>What this measures</h2>
<p>16 sentence patterns × eight readings × eight variations produced 1,024 examples. Screening removed 19 exact repeats or close matches to earlier material. The resulting 1,005 prompts share wording, so they cannot stand in for 1,005 independent users. An informal typo version drops a letter, lowercases the text and removes final punctuation. Speech is typed filler, with no audio recognition. Some wording is deliberately awkward. Requests for several readings require deferral under the single-read rule.</p>
<p>All 21 methods saw the same shuffled inputs in one pass on the phone. The eight core models had one warmup each. The legacy methods ran in groups. Small timing gaps can reflect run order. No model or threshold was changed. <a href="decisions.csv">All decisions</a> · <a href="summary.json">Counts and paired changes</a></p>
<script>
const [D,C]=DATA,$=k=>document.getElementById(k)
for(const k in C)$('model').add(new Option(k,k))
$('model').value='div4'
for(let i=0;i<128;i++)$('family').add(new Option(i+1,i))
const kinds=['direct','typo','speech','brief','multiple','other device','past','instructions']
function draw(){
 const t=$('body');t.replaceChildren()
 for(const kind of kinds){
  let i=D.findIndex(x=>x.group===+$('family').value&&x.kind===kind)
  if(i<0)continue
  const x=D[i],a=C[$('model').value][i],right=x.label==='pass'?a==='pass':a===x.label||a===x.label+'.'+x.field
  const tr=t.insertRow()
  for(const v of [kind,x.q,x.field||'pass',a,right?'Correct':a==='pass'?'Missed':x.label==='pass'?'Unwanted':'Wrong'])tr.insertCell().textContent=v
  tr.lastChild.className=right?'good':'bad'
 }
}
$('model').onchange=$('family').onchange=draw
$('next').onclick=()=>{$('family').value=(+$('family').value+1)%128;draw()}
draw()
</script></html>'''
(p/'report.html').write_text(s.replace('OVERALL',overall).replace('STYLES',styles).replace('=DATA,','='+json.dumps([D,C])+','))
