from pathlib import Path
p=Path('balanced/report.py')
s=p.read_text().replace("z=M['focus']", """import statistics
speed=read('speed');diag=read('diagnostics')
def quant(a,level):return round(sorted(a)[int(level*len(a))-1],3)
timing=table('Model|Alternating median ms|95th ms|99th ms',[[k,round(statistics.median(v),3),quant(v,.95),quant(v,.99)] for k,v in speed['out'].items()])
gates=table('Model|Same guess /64|Both guesses correct /64|Both allowed and correct /64|Blocked by other checks /128|Blocked by score /128',[[k,diag[k].get('same',0),diag[k].get('both',0),M[k]['both'],diag[k].get('auxiliary gate',0),diag[k].get('score',0)] for k in order[:8]])
z=M['focus']""")
s=s.replace("'''+pairs+detail+", """'''+pairs+'''
<h2>What happened before the confidence checks?</h2>
<p>Focus selected the same field in 44 of the 64 reversed pairs. It identified both requested fields in 15 pairs, but no pair received two correct proposals after the checks. In one example it chose battery health both when health could wait and when percentage could wait. Loosening the threshold would leave those mistakes in place. <a href="reversals.csv">Inspect all pre-decision guesses</a>.</p>'''+gates+detail+""")
s=s.replace('<h2>What changed</h2>', """<h2>Speed with alternating order</h2><p>Four warmed models handled the same 320 prompts, rotating the first model on each prompt. Each result was checked against the original pass. Timing includes text processing, inference and route selection only.</p>'''+timing+'''
<h2>What changed</h2>""")
p.write_text(s)
