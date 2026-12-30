"""Match the private end-to-end report to the staged or installed artifacts."""
import hashlib
import json
import sys
from pathlib import Path

def verify(mode,case,report,manifest):
    if mode not in ('candidate','installed') or report.get('candidate')!=(mode=='candidate'):
        raise ValueError('Wrong launch path')
    if not report['verified'] or report['clean_exits']!=report['reopened']+1:
        raise ValueError('No verified journal')
    for key,path in [('plugin_hash','src/phone-output.js'),('daily_hash','src/daily.js')]:
        if report.get(key)!=manifest[path]:
            raise ValueError('Different release tested')
    expected={'today':4,'dec17':4,'history':2,'controls':4}
    if len(report['turns'])!=expected[case]:
        raise ValueError('Case length mismatch')
    for turn in report['turns']:
        if turn['allowed']!=turn['calls'] or turn['blocked'] or turn['errors']:
            raise ValueError('Unverified action')
        if turn['calls']:
            if not turn['tasks'] or turn['tasks'][-1]['inFlight']:
                raise ValueError('Call without committed checkpoint')
            if not all(res['isError'] is False and res['name']=='workbench' for res in turn['results']):
                raise ValueError('Expected successful workbench result')
    if case=='controls':
        tasks=[t['tasks'][-1] for t in report['turns']]
        if tasks[2]['decision']!='cancel' or tasks[3]['decision']!='visual':
            raise ValueError('Wrong withdrawal or image decision')
        if tasks[3]['done'] or 'no live reading' not in report['turns'][3]['reply'].lower():
            raise ValueError('Image response does not distinguish the source')
    if case=='today':
        t=report['turns']
        if [x['tasks'][-1].get('decision') for x in t[2:]]!=['continue','progress']:
            raise ValueError('Follow-up intent lost')
        for turn in t[1:]:
            if turn['tasks'][-1]['done']!=['storage','screenshots'] or turn['tasks'][-1]['ids']!=t[1]['tasks'][-1]['ids']:
                raise ValueError('Restart did not preserve both original receipts')
    if case=='history' and report['turns'][1]['tasks'][-1]['done']!=['storage']:
        raise ValueError('Unexpected reading for the disk-only question')

if __name__=='__main__':
    mode,case,report=sys.argv[1:]
    manifest=Path('deploy/manifest.json')
    verify(mode,case,json.loads(Path(report).read_bytes()),json.loads(manifest.read_bytes()))
    print('Verified release and task checkpoints',hashlib.sha256(manifest.read_bytes()).hexdigest()[:12],mode,case)
