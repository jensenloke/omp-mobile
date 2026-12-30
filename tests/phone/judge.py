"""Check durable OMP outcomes on the handset. No prompts, readings or replies on stdout."""
from pathlib import Path
import json, sys

STORAGE={"command":"df -h /sdcard"}
BATTERY={"command":"termux-battery-status"}
SCREENS={"op":"phone_review","query":"screenshots"}

def require(condition,why):
    if not condition: raise ValueError(why)
def actions(t):
    return [{k:v for k,v in x['arguments'].items() if k!='i'} for x in t['tool_calls']]
def check(t,expect,phrases=(),end=None):
    require(all(x['name']=='workbench' for x in t['tool_calls']),"unexpected tool")
    require(actions(t)==expect,"incorrect tool sequence")
    require(t['receipts']==len(expect) and not(t['errors'] or t['blocked'] or t['menu_fallback']),"missing or failed receipt")
    require(all(p.lower() in t['reply'].lower() for p in phrases),"missing answer evidence")
    if end:
        require(t['tasks'] and t['tasks'][-1]['state']==end and t['tasks'][-1]['ready'],"wrong task checkpoint or model unavailable")
        if expect:
            s=t['tasks'][-1]
            require(len(s['ids'])==len(set(s['ids']))==len(expect) and s['done']==s['tasks'],"verification incomplete")
    if not expect:
        require(not t['allowed'],"unexpected action")
def judge(case,report):
    require(report['verified'] and report['clean_exits']==report['reopened']+1,'journal verification or close failed')
    turns=report['turns']
    if case=='today':
        require(report['reopened']==1 and len(turns)==4,'restart missing')
        check(turns[0],[],['Bash','approve','workbench','text-only'],'idle')
        check(turns[1],[STORAGE,SCREENS],['shared storage','free of','screenshots','total','only','approve'],'metadata_only')
        for t in turns[2:]:
            check(t,[],['storage','screenshot','only','approve'],'metadata_only')
            require('Workbench can' not in t['reply'],'unrequested menu repeated')
    if case=='dec17':
        require(report['reopened']==1 and len(turns)==4,'restart missing')
        check(turns[0],[],['offline'])
        require(actions(turns[1]) in ([STORAGE,BATTERY],[BATTERY,STORAGE]),"missing compound check")
        check(turns[1],actions(turns[1]),['shared storage','free of','battery health','charged'],'complete')
        for t in turns[2:]:
            check(t,[],['no bash approval was needed'])
    if case=='history':
        require(len(turns)==2,'missing earlier request')
        check(turns[0],[],['Bash','approve','workbench','text-only'],'idle')
        check(turns[1],[STORAGE],['shared storage','free of'],'complete')
    if case=='controls':
        require(len(turns)==4,'missing controls')
        check(turns[0],[BATTERY],['charged'],'complete')
        check(turns[1],[BATTERY],['charged'],'complete')
        require(any(t['tasks'][-1]['source']=='minilm-review+qwen' for t in turns[:2]),'no learned review')
        check(turns[2],[],['cancel'],'cancelled')
        check(turns[3],[],['screenshot'])
    if case not in ('today','dec17','history','controls'): raise ValueError('unknown case')
    print(json.dumps(dict(case=case,passed=True,turns=len(turns),reopened=report['reopened'],calls=sum(t['calls'] for t in turns),errors=sum(t['errors'] for t in turns),elapsed=[t['elapsed_s'] for t in turns],sources=[t['tasks'][-1]['source'] if t['tasks'] else 'existing' for t in turns])))
if __name__=='__main__':
    judge(sys.argv[1],json.loads(Path(sys.argv[2]).read_bytes()))
