from pathlib import Path
import json
p=Path('transfer')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');C=read('choices');M=read('summary')
order=['expanded','div4','cost4','repeat','simple','replicate','prior','contrast']
order+= [k for k in M if k not in order]
def table(head,rows):
 s='<div class=scroll><table><thead><tr>'+''.join('<th>'+t+'</th>' for t in head.split('|'))+'</tr></thead><tbody>'
 for row in rows:s+='<tr class="'+('hi' if row[0]=='expanded' else '')+'">'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>'
 return s+'</tbody></table></div>'
def comparison(k):
 m=M[k];return [k,*m['main'],m['by']['clean'][0],m['by']['edited'][0],m['complete'],*[f'{t:.3f}' for t in m['lat']]]
t=table('Approach|Correct /640|False /320|Wrong /640|Clean /320|Typo /320|All three /320|p50 ms|p95|p99',[comparison(k) for k in order])
f=table('Approach|Correct /39|False /40|Wrong /39',[[k,*M[k]['free']] for k in order])
types=['multi','target','time','advice','statement','deny','scope','condition']
e=table('Approach|Multiple|Other device|Time|Advice|Statement|Refusal|Scope|Conditional',[[k,*[M[k]['by'][a][1] for a in types]] for k in order[:8]])
S=read('sensitivity')
extra=table('Approach|Original false /320|With typo /320|New false|Stopped firing',[[k,x['before'],x['after'],x['new'],x['removed']] for k,x in S.items()])
a=M['expanded'];b=M['div4'];z=a['vs']['div4'];ok=z['ci'][0][0]>0 and z['ci'][1][1]<=0 and a['main'][2]<=b['main'][2]
def interval(i):return ('%+.1f points [%+.1f, %+.1f]'%(z['delta'][i],*z['ci'][i]))
s='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM · New wording test</title>
<style>body{max-width:1200px;padding:3vw;margin:auto;background:#f6f6ef;color:#153832;font:16px/1.55 system-ui}h1{font-size:clamp(38px,5vw,62px);line-height:1.07;letter-spacing:-.045em;margin:18px 0}h2{margin:34px 0 10px;letter-spacing:-.02em}p{max-width:88ch}small,b,a{color:#006654}.scroll{background:white;border:1px solid #d7e1dd;border-radius:13px;padding:12px;overflow:auto}table{border-collapse:collapse;width:100%;font:14px/1.5 system-ui;font-variant-numeric:tabular-nums}td,th{padding:8px;white-space:nowrap;text-align:right;border-bottom:1px solid #e4eae6}th{background:#164a40;color:white;position:sticky;top:0}tr.hi{background:#d2f4df;font-weight:bold}tr:hover{background:#fff3ca}td:first-child,th:first-child{text-align:left}select,input{padding:8px;border-radius:6px;background:white;color:#164a40;border:1px solid #a9bdb4;font:inherit;max-width:100%}#details{max-height:475px}#details td:first-child{white-space:normal;min-width:220px}td.bad{color:#b33716;font-weight:bold}td.hit{color:#00634e}</style>
<small>OMP-MOBILE　 /　 DGX SPARK → OPPO FIND N5　 /　 25 DEC 2026</small>
<h1>Did training on variations help?</h1>
<p>''' + ('The new model met the predeclared improvement rule on these generated examples.' if ok else 'The new model fell short of the predeclared improvement rule on these generated examples.')+''' Changes against Div4 use 97.5% intervals for each of two primary measures, resampling whole wording families.</p>
<p><b>Correct coverage</b> '''+interval(0)+'''<br><b>Unwanted reads</b> '''+interval(1)+'''</p>
<h2>320 matched sets</h2><p>Each set contains a direct request, a spelling variation and a similar prompt that should be passed to the full assistant. Correct requires tool and field where available. Older tool-only baselines have an easier criterion. False counts reads that should have been deferred. Wrong counts incorrect readings for supported requests. Timing covers routing alone.</p>'''+t+'''
<h2>What if a request that should be deferred also contains a typo?</h2><p>In the main test only supported requests had a spelling change. In this follow-up the same edits were applied to all 320 requests that should be passed to the full assistant. No model settings changed. <a href="stress.csv">View paired errors</a>.</p>'''+extra+'''
<h2>Look at individual decisions</h2>
<label>Compare <select id=a></select></label> <label>with <select id=b></select></label>
<select id=category aria-label="Test subset"><option>All</option><option>Matched</option><option>Freeform</option><option>False reads by A</option><option>Misses by A</option><option>Wrong field by A</option></select>
<label><input type=checkbox id=diff> Differences only</label> <input id=query placeholder="Find text or field" aria-label="Find question">
<p id=count></p><div id=details class=scroll><table><thead><tr><th>Prompt</th><th>Set</th><th>Type</th><th>Expected</th><th>A</th><th>B</th></tr></thead><tbody id=rows></tbody></table></div>
<h2>Unwanted reads by request type</h2><p>Each column contains 40 requests. Lower is better. Multiple readings should be deferred because the experiment permits one field per turn.</p>'''+e+'''
<h2>79 separately written questions</h2><p>This smaller sample tests less structured phrasing. All questions are synthetic and share an author with the matched test. One question was screened out before scoring.</p>'''+f+'''
<h2>What changed</h2><p>Expanded adds 1,131 previous test variants and 1,400 more examples with spelling or speech variations. Simple uses only those 1,131. Repeat spends the same number of updates on extra samples from the original training set. Replicate repeats Expanded with another random seed. All four use the previous Div4 decision settings. The test ran without USB and without running the requested actions. No production model was replaced.</p>
<p><a href="decisions.csv">Every decision</a> · <a href="summary.json">Results and intervals</a> · <a href="protocol.md">Frozen protocol</a> · <a href="README.md">Reproduction notes</a></p>
<script>
const [D,C]=DATA,$=k=>document.getElementById(k)
for(const id of ['a','b'])for(const k in C)$(id).add(new Option(k,k))
$('a').value='expanded';$('b').value='div4'
const ids=D.map((x,i)=>i).sort((i,j)=>D[i].pair-D[j].pair||(['clean','edited'].indexOf(D[i].kind)+3)%3-(['clean','edited'].indexOf(D[j].kind)+3)%3)
function draw(){
 const body=$('rows');body.replaceChildren();let n=0
 for(const i of ids){
 const r=D[i],a=C[$('a').value][i],b=C[$('b').value][i],g=$('category').selectedIndex
 const good=t=>r.label===t||r.label+'.'+r.field===t
 if($('diff').checked&&a===b||!(r.q+' '+r.field+' '+r.kind).toLowerCase().includes($('query').value.toLowerCase()))continue
 if(![true,r.group>=0,r.group<0,!r.field&&a!=='pass',r.field&&a==='pass',r.field&&a!=='pass'&&!good(a)][g])continue
 const tr=body.insertRow();n++
 for(const v of [r.q,r.pair,r.kind,r.field||'pass'])tr.insertCell().textContent=v
 for(const v of [a,b]){let cell=tr.insertCell();cell.textContent=v;cell.className=good(v)?'hit':'bad'}
 }
 $('count').textContent=n+' prompts'
}
for(const id of ['a','b','category','diff','query'])$(id).oninput=draw
draw()
</script></html>'''
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps([D,C]).replace('</','<\\/')+','))
