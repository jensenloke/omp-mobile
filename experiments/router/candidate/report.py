import json,statistics
from pathlib import Path
p=Path('candidate')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('test');M=get('summary');C=get('choices');R=get('forced')
order=['cross','jointrole','cross2','jointrole2','ranker','nonece','ranker2','nonece2','tagged','tagged2','controlspan','swaploss','swapce','loss2','ce2','focus','fields','expanded','div4']
order+=[k for k in M if k not in order]
def table(head,rows):
 s='<div class=scroll><table><thead><tr>'+''.join('<th>'+a+'</th>' for a in head.split('|'))+'</tr></thead><tbody>'
 for r in rows:
  s+='<tr class="'+('hi' if r[0]=='cross' else '')+'">'+''.join('<td>'+str('—' if x is None else x)+'</td>' for x in r)+'</tr>'
 return s+'</tbody></table></div>'
def main(k):
 m=M[k];v=m['by']['flip']
 return [k,m['trios'],m['by']['neither'][1],m['pairs'],m['cues'],m['complete'],v[0],m['wrong'],768-v[3],m['false'],*[round(x,3) for x in m['lat']]]
t=table('Method|All three /384|Unwanted /384|Reversals /384|Cue changes /384|All four /192|Hits /768|Wrong /768|Deferred /768|False /256|p50 ms|p95|p99',[main(k) for k in order])
def supplemental(k):
 m=M[k]['by'];return [k,m['clean'][0],m['typo'][0],m['clean'][2],m['typo'][2],m['defer'][1],m['deferTypo'][1],*m['free'][:3]]
f=table('Method|Clean hit|Typo hit|Clean wrong|Typo wrong|Clean false|Typo false|Free hit|Free false|Free wrong',[supplemental(k) for k in order])
r=table('Method|All three /384|Neither on deferrals /384|Neither on requests /768|Correct reading /768|Correct but blocked',[[k,*[M[k]['rank'][j] for j in ['trios','neither','declined']],M[k]['raw']['hits'],M[k]['raw']['rejected']] for k in order if k in R])
def change(v):return '%+.2f [%+.2f, %+.2f]'%tuple(v)
ci=table('Paired change, percentage points|All three correct|Wrong field or tool|Unwanted proposal',[[k+' vs '+b,*[change(v[s]) for s in ['success','wrong','false']]] for k in order for b,v in M[k].get('vs',{}).items()])
times=get('speed')['out']
speed=table('Method|Median ms|95th ms|99th ms',[[k,round(statistics.median(v),3),round(sorted(v)[303],3),round(sorted(v)[316],3)] for k,v in times.items()])
group={}
for i,x in enumerate(D):
 if x['kind'] in ['flip','neither']:group.setdefault(x['set'],{})[x['slot']]=i
def breakdown(k,style):
 cnt=[0,0,0,0]
 for m in group.values():
  if D[m[0]]['type']!=style:continue
  ok=[C[k][m[j]]==D[m[j]]['label']+'.'+D[m[j]]['field'] for j in range(4)]
  for j in range(2):
   bad=C[k][m[j+4]]!='pass'
   cnt[0]+=int(ok[j] and ok[j+2] and not bad)
   cnt[1]+=int(bad)
  cnt[2]+=sum(C[k][m[j]]!='pass' and not ok[j] for j in range(4));cnt[3]+=sum(ok)
 return cnt
cat=table('Method|Wording|All three /96|Unwanted /96|Wrong /192|Hits /192',[[k,t,*breakdown(k,t)] for k in order[:8] for t in ['ordinal','correction','context','exclusion']])
tops=get('codes');summary=get('roleSummary')
def pct(x):return format(x,'.1%')
tab=table('Method|Macro F1|Requested F1|Rejected F1|Mentioned F1|Both correct /1152|All eight /1152|Absent recall|Role median ms',[[k,pct(v['macro']),*map(pct,v['byRole']),v['exactNamed'],v['exactEight'],pct(v['absent']/v['absentN']),round(v['roleMs'][0],2)] for k,v in summary.items()])
cm=table('Method|Actual|Called requested|Rejected|Mentioned|Absent',[[k,a,*v['named'][i]] for k,v in summary.items() for i,a in enumerate(['Requested','Rejected','Mentioned'])])
s='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM • Which reading wins?</title>
<style>body{margin:auto;max-width:1240px;padding:3vw;font:16px/1.55 system-ui;color:#17372f;background:#f4f5ef}h1{font-size:clamp(34px,5vw,62px);line-height:1.04;letter-spacing:-.04em;margin:18px 0}h2{margin:36px 0 8px}p{max-width:88ch}small,b,a{color:#006858}.scroll{overflow:auto;background:white;border-radius:12px;border:1px solid #cddbd4;padding:12px}td,th{padding:7px 9px;text-align:right;white-space:nowrap;border-bottom:1px solid #e2ebe5}td:first-child,th:first-child{text-align:left}th{background:#18463b;color:white;position:sticky;top:0}table{width:100%;border-collapse:collapse;font:14px/1.5 system-ui;font-variant-numeric:tabular-nums}tr.hi{background:#daefde;font-weight:bold}tr:hover{background:#eef6e5}select,input,button{border:1px solid #adc6b9;background:white;color:#134838;padding:8px;font:inherit;border-radius:6px;max-width:100%}button{cursor:pointer;background:#164835;color:white}#detail{max-height:480px}#detail td:first-child{white-space:normal;min-width:260px}td.bad{color:#a83512;font-weight:bold}td.ok{color:#00684d;font-weight:bold}td.skip{color:#72736b}</style>
<small>OMP-MOBILE　 /　 DGX SPARK → OPPO FIND N5　 /　 25 DEC 2026</small>
<h1>Which reading did you ask for?</h1>
<p><b>The candidate model caught more absent fields but missed clear cancellations.</b> The first run labeled both named readings correctly on 633 of 1,152 prompts. The repeat got 592. Their gains over a single-pass model were inconsistent. <a href="README.md">Read the study</a></p>
<p><b>Cross</b> pairs each question with all eight candidate descriptions in a batch. <b>Jointrole</b> uses one question embedding for eight separate decisions. Suffix 2 identifies the second seed. Both use the same training questions and role labels.</p>
<p>Macro F1 weights the three named roles equally. The six absent fields per question are measured separately. Exact scores count prompts. The role timing excludes the prior ranker used as a safety check.</p>'''+tab+'''
<h2>Where roles get confused</h2>'''+cm+'''
<h2>What changed at the tool boundary?</h2>
<p>On two-field requests the original ranker was correct 374 times and wrong 13 times. Adding Cross corrected two wrong readings, blocked the remaining 11, and also blocked 121 correct readings. The first run still proposed 27 unwanted reads on 384 deferrals. <a href="overlap.json">Review the paired changes</a></p>
<h2>Routing changes after policy checks</h2><p>The router requires a single confident request. The prior ranker must authorize the same tool. Each trial requires both requested readings and the deferral to be correct.</p>'''+ci+'''
<p>Paired changes in percentage points with 98.33% intervals from 10,000 resamples of 24 wording frames. Positive changes in either error column mean more errors. This is a synthetic test.</p>
<h2>Inspect a set of six</h2>
<label>A <select id=a></select></label> <label>B <select id=b></select></label> <label>Set <select id=set></select></label> <button id=next>Next set</button>
<p><label><input type=checkbox id=raw> Show choices before policy checks</label> <label><input type=checkbox id=diff> Differences only</label> <input id=q placeholder="Find text or field" aria-label="Search"></p>
<p id=count></p><div id=detail class=scroll><table><thead><tr><th>Question</th><th>Set</th><th>Expected</th><th>A</th><th>B</th><th>Expected roles</th><th>Roles A</th><th>Roles B</th></tr></thead><tbody id=body></tbody></table></div>
<p>Rows 1, 3 and 5 form one trial. Rows 2, 4 and 6 reverse the names. Pass means leave the prompt to the full assistant. The role columns omit absent fields. Reference roles cover the six-question sets. The raw view shows the role decision before the safety pass or the older model’s top field.</p>
<h2>All 45 approaches</h2><p>Unwanted counts proposals on the neither prompts. Wrong counts erroneous proposals on requests. False covers the separate 256 guard prompts. Reversals swap the names. Cue changes swap which one the user wants. All four covers both orders and both requests. Dashes indicate no field output. Times measure routing in milliseconds.</p>'''+t+'''
<h2>Before policy checks</h2><p>For role models, none means no unique request cleared the fixed role thresholds. Earlier models use the top field label. The final router may also defer for other reasons.</p>'''+r+'''
<h2>Wording breakdown</h2>'''+cat+'''
<h2>Ordinary requests and deferrals</h2><p>Each clean and typo column is out of 128. The freeform sample contains 16 single requests and 16 deferrals. The prompts are synthetic and share one author.</p>'''+f+'''
<h2>Rotating the model order</h2><p>The four models took turns going first across 320 prompts. Each decision was checked against its original run. Times exclude startup, transport, tool execution and generation.</p>'''+speed+'''
<p><a href="roles.csv">Role labels</a> · <a href="decisions.csv">All proposals</a> · <a href="summary.json">Counts and intervals</a> · <a href="protocol.md">Frozen protocol</a> · <a href="README.md">Study notes</a></p>
<script>
const [D,C,R,T,F]=DATA,$=k=>document.getElementById(k)
for(const id of ['a','b'])for(const k in C)$(id).add(new Option(k,k))
$('a').value='cross';$('b').value='jointrole'
const ids=D.map((x,i)=>i).sort((i,j)=>D[i].set-D[j].set||D[i].slot-D[j].slot)
for(const s of new Set(ids.map(i=>D[i].set)))if(s<500)$('set').add(new Option(s+' · '+D[ids.find(i=>D[i].set===s)].type,s))
for(const [k,v] of [['All six-way sets',-1],['Ordinary checks',-2],['Freeform',-3]])$('set').add(new Option(k,v))
function draw(){
 const t=$('body');t.replaceChildren();let n=0
 const ka=$('a').value,kb=$('b').value
 $('raw').disabled=!(R[ka]&&R[kb]);const raw=$('raw').checked&&!$('raw').disabled
 for(const i of ids){
 const x=D[i],s=+$('set').value
 if(!(s>=0?s===x.set:s===-1?x.set<500:s===-2?x.set>=500&&x.set<1000:x.set>=1000))continue
 if(!(x.q+' '+x.field).toLowerCase().includes($('q').value.toLowerCase()))continue
 const a=raw?R[ka][i]:C[ka][i],b=raw?R[kb][i]:C[kb][i]
 if($('diff').checked&&a===b)continue
 const row=t.insertRow();n++
 for(const v of [x.q,x.set,x.field||'pass'])row.insertCell().textContent=v
 for(const v of [a,b]){
 const c=row.insertCell();c.textContent=v
 c.className=v===(raw?(x.field||'none'):x.field?x.label+'.'+x.field:'pass')?'ok':v==='pass'?'skip':'bad'
 }
 for(const role of [x.roles,T[ka]?.[i],T[kb]?.[i]]){
 const cell=row.insertCell()
 cell.textContent=role?[...role].flatMap((v,j)=>v==='A'?[]:[F[j]+' '+({R:'requested',X:'rejected',M:'mentioned'})[v]]).join(' · ')||'All absent':'—'
 cell.style && (cell.style.whiteSpace='normal')
 }
 }
 $('count').textContent=n+' prompts'
}
for(const id of ['a','b','raw','set','diff','q'])$(id).oninput=draw
$('next').onclick=()=>{$('set').selectedIndex=($('set').selectedIndex+1)%192;draw()}
draw()
</script></html>'''
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps([D,C,R,tops,get('fields')]).replace('</','<\\/')+','))
