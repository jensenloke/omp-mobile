from metrics import *
R=read('results');M=R['models'];L=read('locked')
def table(headers,rows):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+s+'</th>' for s in headers.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(s)+'</td>' for s in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def nums(v):return ' / '.join(map(str,v))
def ci(m,i):return '%.1f [%.1f, %.1f]'%(m['diff'][i],*m['ci'][i])
def main(k,m):
 h,f,w=m['counts'];n=h+f+w
 return [k,*m['counts'],m['pairs'],'%.1f%%'%(100*h/n) if n else '—',ci(m,0),ci(m,1),*['%.3f'%x for x in m['lat']]]
t=table('Router|Hits|False|Wrong|Pairs|Precision|Δ hits pp [95%]|Δ false pp [95%]|p50 ms|p95|p99',[main(k,m) for k,m in M.items()])
d=read('devstats')
perf=table('Model|Score|Brier ↓|ECE ↓|AURC ↓|Matched H/F/W|Init ms|First ms|Peak MiB|Live ms|Dev shifts / 810',[[k,c['kind'],*['%.3f'%M[k][x] for x in ['brier','ece','aurc']],nums(M[k]['match']),*['%.1f'%M[k][x] for x in ['init','cold','peak','live']],d[k][c['kind']].get('parity',{}).get('different','—')] for k,c in L.items()])
ab=table('Spark run|Fixed 0.994|Negative p95 logit|Raw fit|Temperature fit|Stack fit',[[k,nums(m['common']),round(m['negative95'],2),*[nums(m[x]) for x in ['raw','temp','stack']]] for k,m in read('ablations').items()])
cat=table('Family · 64 pairs|Prior|Contrast|Cost4|Div4|Div12',[[s,*[nums(M[k]['kinds'][s]) for k in ['prior','contrast','cost4','div4','div12']]] for s in M['prior']['kinds']])
extra=table('Freeform · 48 supported, 48 deferrals|Hits|False|Wrong',[[k,*v] for k,v in R['supp'].items()])
html=(p/'template.html').read_text()
for name,value in [('MAIN',t),('PERF',perf),('AB',ab),('CAT',cat),('EXTRA',extra),('DATA',json.dumps([read('blind'),read('points'),L,M]).replace('</','<\\/'))]:html=html.replace('@'+name+'@',value)
(p/'report.html').write_text(html)
