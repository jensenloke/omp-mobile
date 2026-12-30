"""Purely local checks using synthetic messages, a scripted PTY and a Node guard probe."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import json
import os
import subprocess
import sys
import unittest
import uuid

import replay as r

HERE = Path(__file__).parent
MOCK = """
import sys, os, json
from pathlib import Path
args=sys.argv[1:]
folder=Path(os.environ['FOLDER'])
a=folder/'agent'
s=a/'sessions'
s.mkdir(exist_ok=True)
file=s/'index.jsonl'
sid='edd5c069-2825-49fc-947e-861c401c55f4'
def row(d):
    with file.open('a') as f:
        print(json.dumps(d),file=f)
def msg(role,text,**kw):
    row({'type':'message','message':dict(role=role,content=text,**kw)})
def observe(name):
    with (a/'events').open('a') as f:
        print(name,file=f)
if '--resume' in args:
    assert args[args.index('--resume')+1]==sid and file.is_file()
    assert 'mobile-task-v1' in file.read_text()
else:
    assert '35b' in args and not file.exists()
    row({'type':'session','id':sid})
observe('ready')
print('35B Qwen4 32K',flush=True)
for line in sys.stdin:
    line=line.strip()
    if line=='/phone':
        print('Profile phone',flush=True)
        continue
    if line=='/exit':
        break
    if line=='unsafe':
        print('Allow phone file read?',flush=True)
        forbidden=sys.stdin.readline()
        (folder/'unexpected-input').write_text(forbidden)
        continue
    msg('user',line)
    observe('provider')
    (folder/'last-stats.json').write_text(json.dumps(dict(context=32768,generated=11,sensitive='omit')))
    if line in ('activity', 'wrong'):
        observe('allowed')
        query = 'screenshots' if line=='activity' else 'screen_text'
        msg('assistant',[{'type':'toolCall','id':'one','name':'workbench','arguments':{'op':'phone_review','query':query}}],provider='phone',model='qwen4-35b-a3b-32k',stopReason='toolUse')
        msg('toolResult','fake-private-receipt',toolName='workbench',toolCallId='one',isError=False)
    if line=='broken':
        msg('toolResult','fake-private-receipt',toolName='workbench',toolCallId='bad',isError=False)
    row({'type':'custom','customType':'mobile-task-v1','data':{'kind':'test'}})
    msg('assistant','fake-private-text',provider='phone',model='qwen4-35b-a3b-32k',stopReason='stop')
    observe('end')
"""


class Tests(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory(dir=HERE)
        self.addCleanup(td.cleanup)
        self.w = Path(td.name)
        (self.w/'agent').mkdir()
        self.args = SimpleNamespace(resume_after=[1],timeout=8,session_id=None,turns=self.w/'turns')
        (self.w/'child.py').write_text(MOCK)

    def test_unsafe_input(self):
        for s in ['!cmd','   /quit','\x1b[b','a\nB', ' ', '\t', 'a\rb','\u200e']:
            self.args.turns.write_text(json.dumps(['a',s]))
            with self.assertRaises(r.Failure):
                r.prompts(self.args,self.w)
        for s in [{'op':'write'},{'op':'phone_review','command':'df -h /sdcard'},
                  {'command':'not authorized'},{'op':'test'},{'op':'phone_review'},
                  {'op':'phone_review','query':'screen_text'},{'op':'phone_review','query':'different'}]:
            with self.assertRaises(r.Failure):
                r.reads([json.dumps(s)])
        approved = dict(op='phone_review',query='screenshots')
        self.assertEqual(r.reads([json.dumps(approved)]), [approved])

    def test_source_immutable(self):
        sid = self.args.session_id = str(uuid.uuid4())
        f = self.w/'.omp'/'agent'/'sessions'/'lab'/('case_'+sid+'.jsonl')
        f.parent.mkdir(parents=True)
        data=[{'type':'session','id':sid}] + [{'type':'message','message':{'role':role,
            'content':[{'type':'text','text':value}]}} for role,value in
            [('user','Synthetic question'),('assistant','Never replay'),('user','Follow up')]]
        b=''.join(json.dumps(x)+'\n' for x in data).encode()
        f.write_bytes(b)
        self.assertEqual(r.prompts(self.args,self.w),['Synthetic question','Follow up'])
        self.assertEqual(f.read_bytes(),b)

    def test_wrapped_offer_is_dismissed_only_when_identified(self):
        for banner, expected in [(b'wrapped is ready play not now', [b'\x1b']),
                                 (b'wrapped is ready', []), (b'play not now', []), (b'', [])]:
            writes=[]
            sent=[]
            def pump(duration):
                if sent:
                    return b'profile phone'
                return b'35b 32k ' + banner
            def write(fd, data):
                self.assertEqual(fd,42)
                writes.append(data)
                return len(data)
            term=SimpleNamespace(fd=42,status=None,pump=pump,send=sent.append)
            with patch.object(r,'events',return_value=['ready']), patch.object(r.os,'write',write):
                r.wait_start(term,self.w,0)
            self.assertEqual(writes,expected)
            self.assertEqual(sent,['/phone'])

    def test_launcher_isolated(self):
        candidate = Path('/home/jensen/test-candidate')
        entry = self.w/candidate.relative_to('/')/'src/index.js'
        entry.parent.mkdir(parents=True)
        entry.write_text('export default () => {};')
        installed = self.w/'home/jensen/.local/bin/omp-phone'
        installed.parent.mkdir(parents=True)
        script = '#!/bin/bash\nmobile="$HOME/.local/share/omp-mobile"\nexit 0\n'
        installed.write_text(script)
        self.assertEqual(r.launcher_for(None,self.w,r.HOME,self.w),r.HOME/'.local/bin/omp')
        self.assertEqual(r.launcher_for(candidate,self.w,r.HOME,self.w),r.HOME/'omp-candidate')
        self.assertEqual(installed.read_text(),script)
        self.assertEqual((self.w/'omp-candidate').read_text(),
                         '#!/bin/bash\nmobile=/home/jensen/test-candidate\nexit 0\n')
        versioned = script.replace('exit 0', '    mobile="$HOME/.local/share/omp-daily-123456789abc"\nexit 0')
        installed.write_text(versioned)
        r.launcher_for(candidate,self.w,r.HOME,self.w)
        self.assertEqual(installed.read_text(),versioned)
        self.assertEqual((self.w/'omp-candidate').read_text(),versioned.replace(
            '"$HOME/.local/share/omp-daily-123456789abc"',str(candidate)))
        installed.write_text(versioned+'mobile=/unexpected\n')
        with self.assertRaises(r.Failure):
            r.launcher_for(candidate,self.w,r.HOME,self.w)

    def test_real_safety_guard(self):
        f = self.w/'guard.mjs'
        f.write_text(r.GUARD)
        code = """
import register from './guard.mjs';
import assert from 'node:assert/strict';
const h={};
register({on:(name,fn)=>h[name]=fn});
for(const [toolName,input] of [['bash',{command:'df -h /sdcard'}],['workbench',{op:'write'}],['workbench',{op:'phone_review',query:'screen_text'}],['workbench',{op:'phone_review',query:'screenshots',path:'x'}]]) {
 assert.equal(h.tool_call({toolName,input}).block,true);
}
assert.equal(h.tool_call({toolName:'workbench',input:{op:'phone_review',query:'screenshots',i:'label'}}),undefined);
h.before_provider_request();
h.agent_end();
"""
        env=dict(os.environ,PI_CODING_AGENT_DIR=str(self.w/'agent'),
                 OMP_REPLAY_READS=json.dumps([dict(op='phone_review',query='screenshots')]))
        subprocess.run(['node','--input-type=module','-e',code],check=True,env=env,cwd=self.w)
        self.assertEqual(r.events(self.w),['ready']+['blocked']*4+['allowed','provider','end'])

    def drive(self, inputs):
        cmd=r.command
        def mock(*args):
            return [sys.executable,'-IB',str(self.w/'child.py'),*cmd(*args)]
        rep=dict(verified=False,turns=[],reopened=0,clean_exits=0)
        with patch.object(r,'safe'),patch.object(r,'command',mock),patch.dict(os.environ,FOLDER=str(self.w)):
            r.drive(self.w,r.HOME,'omp',inputs,self.args,[dict(op="phone_review",query="screenshots")],"http://127.0.0.1:45679",self.w,rep)
        return rep

    def test_reopen(self):
        rep=self.drive(['activity','question'])
        self.assertEqual([rep['clean_exits'],rep['reopened'],rep['verified']],[2,1,True])
        self.assertEqual([t['task_entries'] for t in rep['turns']],[1,1])
        self.assertEqual([t['receipts'] for t in rep['turns']],[1,0])
        self.assertEqual([t['stats'] for t in rep['turns']],[[{'context':32768,'generated':11}]]*2)
        self.assertNotIn('fake-private-receipt',str(rep))

    def test_never_approve(self):
        with self.assertRaises(r.Failure) as err:
            self.drive(['unsafe'])
        self.assertIn('approval surfaced',str(err.exception))
        self.assertFalse((self.w/'unexpected-input').exists())

    def test_receipts(self):
        with self.assertRaises(r.Failure) as err:
            self.drive(['broken'])
        self.assertIn('unmatched tool receipt',str(err.exception))

    def test_receipt_scope(self):
        with self.assertRaises(r.Failure) as err:
            self.drive(['wrong'])
        self.assertIn('unapproved tool receipt',str(err.exception))


if __name__=='__main__':
    unittest.main()
