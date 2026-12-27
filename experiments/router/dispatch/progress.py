"""Optional local companion for the snapshot watcher. Display only aggregate progress."""
import collections
import datetime as dt
import html
import json
from pathlib import Path
import subprocess
import sys
import time

root=Path('dispatch')
src=Path(__file__).resolve().parent
def draw():
    log=(root/'watch.log').read_text().splitlines()
    last=next(x for x in reversed(log) if x and x.split()[1].isdigit())
    stamp=dt.datetime.fromisoformat(last.split()[0])
    rows=[json.loads(s) for s in (root/'live-results.jsonl').read_text().splitlines()]
    jobs=json.loads((root/'live-jobs.json').read_text())
    lines=(root/'run.log').read_text().splitlines()
    n=len(rows);total=len(jobs)
    assert n==int(last.split()[1])
    done=lines[-1].startswith('Finished live') and n==total
    stopped=lines[-1].startswith('Stopped')
    status='Finished' if done else 'Stopped' if stopped else 'Benchmark running'
    env=next(s.split() for s in reversed(lines) if s.startswith(('cooling ','pause ')) or s.split()[:1] and s.split()[0].isdigit())
    charge,temp=env[-2:]
    if 'cooling' in lines[-1] or lines[-1].startswith('pause '):
        status='Waiting for charge' if float(charge)<=20 else 'Cooling down'
    count=collections.Counter(x['size'] for x in rows)
    tasks=collections.Counter(x['size'] for x in jobs)
    parts=''.join(f'<div><b>{k} tools</b><span>{count[k]} of {tasks[k]}</span><progress aria-label="{k} tools" value="{count[k]}" max="{tasks[k]}"></progress></div>' for k in sorted(tasks))
    cut=stamp.timestamp()*1000-3600*1000
    recent=sum(x['start']+x['ms']>=cut for x in rows)
    pauses=sum(s.startswith('pause ') for s in lines)
    refresh='' if done or stopped else '<meta http-equiv="refresh" content="45">'
    page=f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">{refresh}
    <title>Find N5 · {n} of {total}</title>
    <style>body{{font:17px/1.55 system-ui;color:#153731;background:#f6f5eb;margin:7vh auto;width:min(90%,720px)}}section{{padding:5%;background:white;border-radius:18px}}h1{{font-size:clamp(36px,7vw,68px);margin:12px 0 0;line-height:1.18;letter-spacing:-.05em}}h2{{font-size:20px;margin:0;color:#00604f}}progress{{width:100%;height:16px;accent-color:#007158}}span{{float:right}}div{{margin-top:22px}}a{{color:#005744;font-weight:600}}small{{display:block;margin-top:16px}}#stale{{color:#b43b19}}</style>
    <p>omp-mobile &nbsp; / &nbsp; OPPO Find N5 &nbsp; / &nbsp; 11 methods</p>
    <section><h2>{html.escape(status)} · {n/total:.0%}</h2><h1>{n} of {total} trials</h1>
    <p>{total-n} remaining · {recent} completed in the hour before the last sync</p>
    <p>{charge}% battery · {temp} °C · {pauses} pauses</p>{parts}
    <p id="stale"></p><small>Last phone sync {stamp:%d %b %Y, %H:%M:%S} SGT. The phone pauses at 39 °C or 20% charge. Cooling time varies.</small>
    <p><a href="dispatch/report.html">Open the interactive results</a></p></section>"""
    if not done and not stopped:
        page+='<script>if(Date.now()-'+str(int(stamp.timestamp()*1000))+'>360000) document.getElementById("stale").textContent="This snapshot is over six minutes old. The current phone state is unknown."</script>'
    Path('dispatch-progress.html').write_text(page)
    return done or stopped

if __name__=='__main__':
    prev=None
    while True:
        try:
            stamp=(root/'watch.log').stat().st_mtime
            if stamp!=prev:
                done=draw()
                for script in ('analyze','handoff','report'):
                    subprocess.run([sys.executable,'-B',str(src/(script+'.py')),'--partial'],check=True,stdout=subprocess.DEVNULL)
                print(dt.datetime.now(),len((root/'live-results.jsonl').read_text().splitlines()),flush=True)
                prev=stamp
                if done or '--once' in sys.argv:break
        except Exception as e:
            print(str(e)[:120],flush=True)
            if '--once' in sys.argv:raise
        time.sleep(15)
