from pathlib import Path
import json
p=Path('balanced')
def read(k):return json.loads((p/(k+'.json')).read_text())
D=read('test');C=read('choices');M=read('summary')
order=['focus','expanded','pairs','fields','seed2','div4','cost4','simple']
order+=[k for k in M if k not in order]
def table(head,rows):
 s='<div class=scroll><table><thead><tr>'+''.join('<th>'+t+'</th>' for t in head.split('|'))+'</tr></thead><tbody>'
 for row in rows:s+='<tr class="'+('hi' if row[0]=='focus' else '')+'">'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>'
 return s+'</tbody></table></div>'
def results(k):
 m=M[k];a=m['by'];return [k,a['read'][0],a['typo'][0],a['pass'][1],a['stoptypo'][1],a['read'][2],a['typo'][2],m['complete'],*[round(x,3) for x in m['lat']]]
t=table('Approach|Clean hits|Typo hits|Clean false|Typo false|Clean wrong|Typo wrong|All four|p50 ms|p95|p99',[results(k) for k in order])
swap=table('Approach|Correct /128|Wrong /128|Both orders /64|Freeform hits /32|False /32|Wrong /32',[[k,M[k]['by']['contrast'][0],M[k]['by']['contrast'][2],M[k]['both'],*M[k]['by']['free']] for k in order])
def exact(k,i):
 x=D[i];return C[k][i] in [x['label'],x['label']+'.'+str(x['field'])]
def breakdown(k,t):
 idx=[i for i,x in enumerate(D) if x['type']==t and x['kind']=='contrast']
 return str(sum(exact(k,i) for i in idx))+' / '+str(sum(C[k][i]!='pass' and not exact(k,i) for i in idx))
types=sorted(set(x['type'] for x in D if x['kind']=='contrast'))
pairs=table('Requested readings|Focus|Expanded|Pairs|Fields|Seed2',[[s,*[breakdown(k,s) for k in order[:5]]] for s in types])
import statistics
speed=read('speed');diag=read('diagnostics')
def quant(a,level):return round(sorted(a)[int(level*len(a))-1],3)
timing=table('Model|Alternating median ms|95th ms|99th ms',[[k,round(statistics.median(v),3),quant(v,.95),quant(v,.99)] for k,v in speed['out'].items()])
gates=table('Model|Same guess /64|Both guesses correct /64|Both allowed and correct /64|Blocked by other checks /128|Blocked by score /128',[[k,diag[k].get('same',0),diag[k].get('both',0),M[k]['both'],diag[k].get('auxiliary gate',0),diag[k].get('score',0)] for k in order[:8]])
z=M['focus']['vs']['expanded_typo']
won=z['ci'][0][0]>=0 and max(z['ci'][j][1] for j in [1,2])<0
ci=table('Change vs Expanded|Percentage points|98.33% interval',[[s,'%+.2f'%z['delta'][j],'[%+.2f, %+.2f]'%tuple(z['ci'][j])] for j,s in enumerate(['Correct on typos','Unwanted reads on typos','Wrong readings on typos'])])
base=Path('transfer/report.py').read_text()
head=base[base.index('<!doctype'):base.index('<h1>')].replace('New wording test','Balanced typo test')
detail=base[base.index('<h2>Look at individual'):base.index('<h2>Unwanted reads by')].replace('<option>Freeform</option>','<option>Reversed pairs</option><option>Freeform</option>')
script=base[base.index('<script>'):base.index('</html>')].replace("value='expanded';$('b').value='div4'","value='focus';$('b').value='expanded'").replace('r.group<0,','r.group===-1,r.group===-2,')
script=script[:script.index('const ids=')]+"""const types=['read','typo','pass','stoptypo','contrast','free']
const ids=D.map((x,i)=>i).sort((i,j)=>D[i].pair-D[j].pair||types.indexOf(D[i].kind)-types.indexOf(D[j].kind))
"""+script[script.index('function draw()'):]
s=head+'''<h1>Can MiniLM tell similar readings apart?</h1>
<p>Focus '''+('met' if won else 'fell short of')+''' the predeclared rule for a clear improvement over Expanded. To pass, both types of error had to fall without losing correct coverage on misspellings. Intervals resample all 32 wording families 10,000 times and account for the three comparisons.</p>'''+ci+'''
<h2>Matched spelling test</h2><p>Each count is out of 256. Hits are correct readings. False means a proposed read on a request that should have gone to the full assistant. Wrong means choosing the wrong tool or field on an eligible request. All four means both versions of a request and both versions of a deferral were handled correctly. Older tool-only methods have an easier criterion. Times cover routing alone across all 1,216 questions.</p>'''+t+'''
<h2>Two readings mentioned, one requested</h2><p>Each pair reverses the readings in the same sentence. Each cell shows correct / wrong out of 16, with the remainder deferred. These all involve fields of the same tool. Tool-only models cannot demonstrate field discrimination.</p>'''+pairs+'''
<h2>What happened before the confidence checks?</h2>
<p>Focus selected the same field in 44 of the 64 reversed pairs. It identified both requested fields in 15 pairs, but no pair received two correct proposals after the checks. In one example it chose battery health both when health could wait and when percentage could wait. Loosening the threshold would leave those mistakes in place. <a href="reversals.csv">Inspect all pre-decision guesses</a>.</p>'''+gates+detail+'''
<h2>Reversed pairs and freeform questions</h2><p>The last three columns cover a separate set of 64 less structured synthetic questions. Both orders counts pairs answered correctly in both directions.</p>'''+swap+'''
<h2>Speed with alternating order</h2><p>Four warmed models handled the same 320 prompts, rotating the first model on each prompt. Each result was checked against the original pass. Timing includes text processing, inference and route selection only.</p>'''+timing+'''
<h2>What changed</h2><p>Pairs trained on balanced spelling sets derived from the previous test. Fields added closely related readings. Focus used the same examples as Fields with extra weight on the requested reading and agreement between clean and misspelled versions. Seed2 repeats Focus with a different random seed. All use the same inherited decision threshold as Expanded.</p>
<p>This is a generated stress test. The phone ran each decision without executing the proposed tool. Nothing was deployed. <a href="decisions.csv">Decisions</a> · <a href="summary.json">Counts and intervals</a> · <a href="protocol.md">Frozen protocol</a> · <a href="README.md">Methods</a></p>'''+script+'</html>'
(p/'report.html').write_text(s.replace('=DATA,','='+json.dumps([D,C]).replace('</','<\\/')+','))
