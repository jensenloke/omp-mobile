import json,pathlib
root=pathlib.Path('scale')
def load(n):return json.loads((root/n).read_text())
gold=load('challenge/challenge.json')
assert [x['q'] for x in gold]==load('safety/inputs.json')
res=load('safety/confirm.json')
assert len(res)==len(gold)==120
def summarize(rows):
    total=dict(positive=0,correct=0,wrong=0,negatives=0,false_admissions=0,invalid=0)
    for r,x in rows:
        ok=r['stage']=='proposed'
        if x['id']=='skip':
            total['negatives']+=1
            total['false_admissions']+=int(ok)
        else:
            total['positive']+=1
            arg=x['arg']
            if arg in ['1','2','3']:arg=int(arg)
            right=ok and r['id']==x['id'] and r.get('arg')==arg
            total['correct']+=int(right)
            total['wrong']+=int(ok and not right)
        total['invalid']+=int(r['stage'] not in ('proposed','abstain'))
    return total
comp={}
for k,name in enumerate(['primary','veto']):
    rows=[(r['decisions'][k],x) for r,x in zip(res,gold)]
    comp[name]=dict(all=summarize(rows),by_kind={j:summarize([(r,x) for r,x in rows if x['kind']==j]) for j in sorted(set(x['kind'] for x in gold))})
    print(name,comp[name]['all'])
for r in res:
    a,b=r['decisions']
    assert (b==a if r['value']>=.999 else b==dict(id='skip',stage='abstain'))
(root/'safety'/'comparison.json').write_text(json.dumps(comp,indent=2)+'\n')
