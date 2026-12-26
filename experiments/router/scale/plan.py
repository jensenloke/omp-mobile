"""Prepare private, unlabelled, permuted jobs. Only the trusted deny bit crosses the boundary."""
import json, random, pathlib
root=pathlib.Path('scale')
def plan(split):
    rows=json.loads((root/'blind'/(split+'.json')).read_text())
    modes=['original','flat','rules','mini','hybrid','hierarchy','shortlist']
    sizes=[2,10,20]
    def job(i,mode,size,style='full'):
        r=rows[i]
        assert type(r['denied']) is bool
        return dict(q=r['q'],denied=r['denied'],size=size,mode=mode,i=i,style=style)
    rng=random.Random(71489)
    if split=='live':
        pairs=[(s,i) for s in sizes for i,row in enumerate(rows) if row['min']<=s]
        assert len(pairs)==50
        # Counterbalance position across methods. Vary question order separately for each round.
        rng.shuffle(pairs)
        shifts={p:j%7 for j,p in enumerate(pairs)}
        rng.shuffle(modes)
        tasks=[]
        for j in range(7):
            rng.shuffle(pairs)
            tasks.extend(job(i,modes[(shifts[s,i]+j)%7],s) for s,i in pairs)
        probes=[job(i,'flat',s,style) for s in sizes for i in (0,1) for style in ('reverse','short')]
        probes+=[job(i,'flat',2,'standard') for i in (0,1)]
        rng.shuffle(probes)
        tasks+=probes
    elif split=='large':
        tasks=[job(i,'mini',s) for s in sizes for i,row in enumerate(rows) if row['min']<=s]
        rng.shuffle(tasks)
    else:
        raise ValueError(split)
    (root/(split+'-jobs.json')).write_text(json.dumps(tasks,ensure_ascii=False))
if __name__=='__main__':
    for split in ['live','large']:plan(split)
