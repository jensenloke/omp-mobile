import json,html
from pathlib import Path
p=Path('natural')
def get(k):return json.loads((p/(k+'.json')).read_text())
M=get('summary')['models'];D=get('labels');C=get('choices')
def tr(row,tag='td',cls=''):
 return '<tr class="'+cls+'">'+''.join('<'+tag+'>'+str(s)+'</'+tag+'>' for s in row)+'</tr>'
head=tr(['Model','Phone hit /2','False /5','Search hit /12','False /49','Wrong /12','Forum false /437','Chat false /66','p50 ms','p95 ms','p99 ms'],'th')
def row(k):
 m=M[k];a,b=m['phone'],m['search']
 return tr([k,a['hit'],a['false'],b['hit'],b['false'],b['wrong'],m['android']['false'],m['wild']['false'],*['%.3f'%v for v in m['lat']]],cls='hi' if k in ['cost4','div4'] else '')
order=['cost4','div4','prior','contrast']+[k for k in M if k not in ['cost4','div4','prior','contrast']]
s='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>OMP · Natural questions</title>
<style>body{background:#f6f5ef;color:#143730;max-width:1240px;padding:3vw;margin:auto;font:16px/1.55 system-ui}h1{font-size:clamp(32px,5vw,64px);line-height:1.05;letter-spacing:-.045em;margin:20px 0}h2{margin-top:34px}small,b,a{color:#006653}p{max-width:88ch}.box{background:white;border:1px solid #d3dbd4;border-radius:14px;padding:16px;overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:7px;text-align:right;white-space:nowrap;border-bottom:1px solid #dde4df}th{position:sticky;top:0;background:#164539;color:white}td:first-child,th:first-child{text-align:left}tr.hi{background:#d8f7df;font-weight:bold}tr:hover{background:#fff0c6}select,input{padding:8px;background:white;border:1px solid #adbbb6;border-radius:5px;font:inherit;max-width:100%}#detail{max-height:480px}#detail td:first-child{white-space:normal;min-width:220px}#detail td:last-child{white-space:normal}#detail small{display:block}</style>
<small>OMP-MOBILE　 /　 OPPO FIND N5　 /　 25 DEC 2026</small>
<h1>Which questions should trigger a read?</h1>
<p><b>Both 4× models avoided all 11 false activations the previous router made on 437 Android support questions.</b> Only two phone prompts that passed overlap screening qualified for a single live reading. Neither model earned a deployment recommendation.</p>
<p>571 screened inputs and 12 overlap controls. Each method ran on the same phone in the same shuffled order. No test question executed a tool. Times measure routing only.</p>
<div class=box><table><thead>'''+head+'''</thead><tbody>'''+''.join(map(row,order))+'''</tbody></table></div>
<p>Hit means correct tool and field where provided. Older tool-only baselines including hybrid and regex have an easier criterion. False counts proposals on deferrals. Wrong counts incorrect readings on eligible prompts. No supported phone prompt received a wrong field from any of the four leading rows. Interpreting the full device_stats operation as permitted would reduce regex phone false routes from two to one.</p>
<h2>Inspect the original decisions</h2><p>Choose a population and two routers. Overlap controls are excluded above. The device history is private. Keep this file local.</p>
<label>Source <select id=g><option>phone</option><option>search</option><option>android</option><option>wild</option><option>overlap</option></select></label>
<label>A <select id=a></select></label> <label>B <select id=b></select></label>
<label><input type=checkbox id=d> Differences only</label> <input id=q placeholder="Find a question" aria-label="Find a question">
<p id=total></p><div id=detail class=box><table><thead><tr><th>Original text</th><th>Expected</th><th>A</th><th>B</th><th>Source</th></tr></thead><tbody id=rows></tbody></table></div>
<h2>How much can we conclude?</h2>
<p>Both 4× candidates improved on prior on exactly the same 11 forum questions. Two-sided paired exact McNemar tests give Holm-adjusted p = 0.00391 across four planned comparisons. Zero of 437 gives a two-sided 95% exact upper bound of 0.84% assuming independent draws from that population. Both candidates also deferred all 66 WildChat questions, as did prior.</p>
<p>Div4 recognized a misspelled battery request and missed a storage request. Cost4 missed both. Both misread a combined plug and charging question. Div4 also returned one field for two additional multi-field prompts. The two phone hit comparisons each have adjusted p = 1. With a single user history and uncertain test provenance these are descriptive cases.</p>
<p>Search text provides a transfer check. The queries were selected manually before scoring and interpreted as standalone messages to the OPPO. Eleven of twelve eligible requests ask for charge level or charging state. Neither real-world intent nor permission can be inferred from a search. Cost4 confused charging with charge percentage. Div4 triggered on three inappropriate searches. Existing hybrid recognized 11 at tool level. Comparing answer correctness requires a field-aware baseline.</p>
<h2>Sources and method</h2>
<p>Phone messages came from OMP user turns. Forum titles come from <a href="https://android.stackexchange.com/">Android Enthusiasts</a> with author, link and licence where recorded. Public chat questions come from <a href="https://huggingface.co/datasets/xlr8harder/wildchat-filtered-prompts">xlr8harder’s filtered AllenAI WildChat prompts</a> (ODC-By). Search text comes from <a href="https://github.com/microsoft/MSMARCO/blob/master/Datasets.md">MS MARCO</a> and <a href="https://arxiv.org/abs/2006.05324">Craswell et al., ORCAS (2020)</a> for local research. See <a href="README.md">methods</a> and <a href="summary.json">full results</a>.</p>
<script>
const [D,C]=DATA, el=k=>document.getElementById(k)
for(const id of ['a','b'])for(const k in C)el(id).add(new Option(k,k))
el('a').value='cost4';el('b').value='div4'
function draw(){
 const rows=el('rows');rows.replaceChildren();let n=0
 D.forEach((r,i)=>{
 const group=r.subset==='overlap'?'overlap':['ms','orcas'].includes(r.src)?'search':r.src,A=C[el('a').value][i],B=C[el('b').value][i]
 if(group!==el('g').value||el('d').checked&&A===B||!r.q.toLowerCase().includes(el('q').value.toLowerCase()))return
 const tr=rows.insertRow();n++
 for(const x of [r.q,r.field||'defer',A,B])tr.insertCell().textContent=x
 let cell=tr.insertCell()
 if(r.link){let link=document.createElement('a');link.href=r.link;link.textContent=r.name+' · '+(r.license||'see original');cell.append(link)}
 else cell.textContent=r.src+' · '+r.id
 })
 el('total').textContent=n+' records'
}
for(const k of ['a','b','g','d','q'])el(k).oninput=draw
draw()
</script></html>'''
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps([D,C]).replace('</','<\\/')+','))
