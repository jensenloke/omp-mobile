import json,statistics
from pathlib import Path
p=Path('span')
def get(k):return json.loads((p/(k+'.json')).read_text())
D=get('test');M=get('summary');C=get('choices');R=get('forced')
order=['tagged','controlspan','tagged2','controlspan2','swaploss','swapce','loss2','ce2','focus','fields','expanded','div4']
order+=[k for k in M if k not in order]
def table(head,rows):
 s='<div class=scroll><table><thead><tr>'+''.join('<th>'+a+'</th>' for a in head.split('|'))+'</tr></thead><tbody>'
 for r in rows:
  s+='<tr class="'+('hi' if r[0]=='tagged' else '')+'">'+''.join('<td>'+str('—' if x is None else x)+'</td>' for x in r)+'</tr>'
 return s+'</tbody></table></div>'
def main(k):
 m=M[k];v=m['by']['flip']
 return [k,m['pairs'],m['cues'],m['complete'],v[0],m['wrong'],768-v[3],m['false'],*[round(x,3) for x in m['lat']]]
t=table('Method|Reversals /384|Cue changes /384|All four /192|Hits /768|Wrong /768|Deferred /768|False /256|p50 ms|p95|p99',[main(k) for k in order])
def supplemental(k):
 m=M[k]['by'];return [k,m['clean'][0],m['typo'][0],m['clean'][2],m['typo'][2],m['defer'][1],m['deferTypo'][1],*m['free'][:3]]
f=table('Method|Clean hit|Typo hit|Clean wrong|Typo wrong|Clean false|Typo false|Free hit|Free false|Free wrong',[supplemental(k) for k in order])
r=table('Method|Same guess /384|Reversals /384|Cue changes /384|All four /192|Correct guesses /768|Correct but blocked',[[k,*[M[k]['raw'][s] for s in ['same','pairs','cues','complete','hits','rejected']]] for k in order if k in R])
def change(v):return '%+.2f [%+.2f, %+.2f]'%tuple(v)
ci=table('Paired change, percentage points|Both directions correct|Wrong field or tool|Unwanted proposal',[[k+' vs '+b,*[change(v[s]) for s in ['success','wrong','false']]] for k in order for b,v in M[k].get('vs',{}).items()])
times=get('speed')['out']
speed=table('Method|Median ms|95th ms|99th ms',[[k,round(statistics.median(v),3),round(sorted(v)[303],3),round(sorted(v)[316],3)] for k,v in times.items()])
group={}
for i,x in enumerate(D):
 if x['kind']=='flip':group.setdefault(x['set'],{})[x['slot']]=i
def breakdown(k,style):
 cnt=[0,0,0,0]
 for m in group.values():
  if D[m[0]]['type']!=style:continue
  ok=[C[k][m[j]]==D[m[j]]['label']+'.'+D[m[j]]['field'] for j in range(4)]
  cnt[0]+=int(ok[0] and ok[1])+int(ok[2] and ok[3]);cnt[1]+=int(all(ok))
  cnt[2]+=sum(C[k][m[j]]!='pass' and not ok[j] for j in range(4));cnt[3]+=sum(ok)
 return cnt
cat=table('Method|Wording|Reversals /96|All four /48|Wrong /192|Hits /192',[[k,s,*breakdown(k,s)] for k in order[:5] for s in ['ordinal','correction','context','exclusion']])
loc=get('localization')
sp=table('Model|Wording|Exact|Rival|Empty|Total|Token F1|Exact and routed correctly',[[k,t,x['exact'],x['rival'],x['empty'],x['n'],round(x['f1'],3),x['exactCorrect']] for k in loc for t,x in loc[k].items() if isinstance(x,dict)])
vocab=Path('vocab.txt').read_text().splitlines()
for k in loc:
 for d,pred,ids in zip(D,get(k)['spans'],get('pieces')):
  import html
  text=d['q'];pos=0;markup=''
  for i,idx in enumerate(ids[1:-1],1):
   piece=vocab[idx].removeprefix('##')
   a=text.lower().replace('’',"'").index(piece,pos)
   assert text[pos:a].strip()==''
   markup+=html.escape(text[pos:a])
   pos=a+len(piece)
   token=html.escape(text[a:pos])
   if i in pred:
    good='mark' in d and d['mark'][0]<=a and pos<=d['mark'][1]
    token='<mark class="'+('right' if good else 'extra' if 'mark' in d else 'plain')+'">'+token+'</mark>'
   markup+=token
  d[k]=markup+html.escape(text[pos:])
s='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MiniLM • Finding the requested reading</title>
<style>mark{color:inherit}mark.right{background:#a9efd2}mark.extra{background:#ffd1aa}mark.plain{background:#c8dcff}#detail td:first-child{min-width:280px;max-width:530px;white-space:normal}body{margin:auto;max-width:1240px;padding:3vw;font:16px/1.55 system-ui;color:#17372f;background:#f4f5ef}h1{font-size:clamp(34px,5vw,62px);line-height:1.04;letter-spacing:-.04em;margin:18px 0}h2{margin:36px 0 8px}p{max-width:88ch}small,b,a{color:#006858}.scroll{overflow:auto;background:white;border-radius:12px;border:1px solid #cddbd4;padding:12px}td,th{padding:7px 9px;text-align:right;white-space:nowrap;border-bottom:1px solid #e2ebe5}td:first-child,th:first-child{text-align:left}th{background:#18463b;color:white;position:sticky;top:0}table{width:100%;border-collapse:collapse;font:14px/1.5 system-ui;font-variant-numeric:tabular-nums}tr.hi{background:#daefde;font-weight:bold}tr:hover{background:#eef6e5}select,input,button{border:1px solid #adc6b9;background:white;color:#134838;padding:8px;font:inherit;border-radius:6px;max-width:100%}button{cursor:pointer;background:#164835;color:white}#detail{max-height:480px}#detail td:first-child{white-space:normal;min-width:260px}td.bad{color:#a83512;font-weight:bold}td.ok{color:#00684d;font-weight:bold}td.skip{color:#72736b}</style>
<small>OMP-MOBILE　 /　 DGX SPARK → OPPO FIND N5　 /　 25 DEC 2026</small>
<h1>Which reading did you ask for?</h1>
<p><b>Word labels made only a small difference to routing.</b> The first model got 102 of 384 reversed pairs right versus 96 for its control. The repeat got 101 versus 93. Neither gain rules out chance variation across wording frames. Both tagged models failed every one of the 96 paired position changes.</p>
<p>The tagged models learn which words name the requested reading. Only the field classifier uses their extra signal. Compare each with its matching control, trained on the same sentences without word labels or weighted pooling. The models ending in 2 repeat the experiment with a different seed.</p>
<p>Exact requires every requested token and no extras. Rival means the model marked exactly the competing reading. Empty means it selected nothing. A partial selection can score token F1 credit.</p>'''+sp+'''
<h2>Routing compared with controls</h2>'''+ci+'''
<p>Brackets give 98.33% paired intervals from 10,000 resamples of whole wording frames for each comparison. Positive changes in the two error columns mean more errors.</p>
<h2>Inspect the four versions</h2>
<label>A <select id=a></select></label> <label>B <select id=b></select></label> <label>Set <select id=set></select></label> <button id=next>Next set</button>
<p><label><input type=checkbox id=raw> Show best guesses before checks</label> <label><input type=checkbox id=diff> Differences only</label> <input id=q placeholder="Find text or field" aria-label="Search"></p>
<p>Show word predictions from <select id=highlight><option value=tagged>Tagged</option><option value=tagged2>Repeat</option></select>. <mark class=right>Green</mark> marks selected parts of the requested phrase. <mark class=extra>Orange</mark> marks extra words. <mark class=plain>Blue</mark> shows predictions where there are no reference spans. The expected column gives the full target.</p><p id=count></p><div id=detail class=scroll><table><thead><tr><th>Question</th><th>Set</th><th>Expected</th><th>A</th><th>B</th></tr></thead><tbody id=body></tbody></table></div>
<p>Rows one and two reverse the names. Rows one and three change the instruction. A pass leaves the request to the full assistant. Best guesses are diagnostics and never authorize a read.</p>
<h2>All 37 approaches</h2><p>Reversals and cue changes require both answers correct. All four requires success on the entire set. Wrong means a proposed read picked the wrong field or tool. False means a proposed read on a deferral. Dashes indicate methods that only choose a tool. Timings cover the router alone.</p>'''+t+'''
<h2>Before the confidence checks</h2><p>Same guess means the model picked the same field when the user asked for the other one. A model that always picks the first field can pass some reversals but will fail the cue change.</p>'''+r+'''
<h2>Which wording worked?</h2>'''+cat+'''
<h2>Ordinary requests and deferrals</h2><p>Each clean and typo column is out of 128. The freeform sample contains 16 single requests and 16 deferrals. The prompts are synthetic and share one author.</p>'''+f+'''
<h2>Rotating the model order</h2><p>The four models took turns going first across 320 prompts. Each decision was checked against its original run. Times exclude startup, transport, tool execution and generation.</p>'''+speed+'''
<p><a href="decisions.csv">All proposals</a> · <a href="summary.json">Counts and intervals</a> · <a href="protocol.md">Frozen protocol</a> · <a href="README.md">Study notes</a></p>
<script>
const [D,C,R]=DATA,$=k=>document.getElementById(k)
for(const id of ['a','b'])for(const k in C)$(id).add(new Option(k,k))
$('a').value='tagged';$('b').value='controlspan'
const ids=D.map((x,i)=>i).sort((i,j)=>D[i].set-D[j].set||D[i].slot-D[j].slot)
for(const s of new Set(ids.map(i=>D[i].set)))if(s<500)$('set').add(new Option(s+' · '+D[ids.find(i=>D[i].set===s)].type,s))
for(const [k,v] of [['All reversals',-1],['Ordinary checks',-2],['Freeform',-3]])$('set').add(new Option(k,v))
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
 row.insertCell().innerHTML=x[$('highlight').value||'tagged']
 for(const v of [x.set,x.mark?x.q.slice(...x.mark):x.field||'pass'])row.insertCell().textContent=v
 for(const v of [a,b]){
 const c=row.insertCell();c.textContent=v
 c.className=v===(raw?x.field:x.field?x.label+'.'+x.field:'pass')?'ok':v==='pass'?'skip':'bad'
 }
 }
 $('count').textContent=n+' prompts'
}
for(const id of ['a','b','raw','set','diff','q','highlight'])$(id).oninput=draw
$('next').onclick=()=>{$('set').selectedIndex=($('set').selectedIndex+1)%192;draw()}
draw()
</script></html>'''
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps([D,C,R]).replace('</','<\\/')+','))
