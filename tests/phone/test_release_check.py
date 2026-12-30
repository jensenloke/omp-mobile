from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
import os, subprocess, json, unittest
import replay as r
from release_check import verify

class TestPhoneRelease(unittest.TestCase):
    def test_block_on_wrong_turn_and_duplicate(self):
        with TemporaryDirectory() as td:
            d=Path(td)
            (d/'guard.mjs').write_text(r.GUARD)
            env=dict(os.environ,PI_CODING_AGENT_DIR=td,OMP_REPLAY_READS=json.dumps(r.schedule('today')[1]),
                     OMP_REPLAY_SCHEDULE=json.dumps(r.schedule('today')))
            script="""
import register from './guard.mjs';
import assert from 'node:assert/strict';
const hooks={};
register({on:(name,fn)=>hooks[name]=fn});
const call = input=>hooks.tool_call({toolName:'workbench',input});
const disk={command:'df -h /sdcard'}, shots={op:'phone_review',query:'screenshots'};
assert.equal(call(disk).block,true);
assert.equal(call(shots).block,true);
hooks.agent_end();
assert.equal(call(disk),undefined);
assert.equal(call(disk).block,true);
assert.equal(call(shots),undefined);
assert.equal(call(shots).block,true);
hooks.agent_end();
assert.equal(call(shots).block,true);
assert.equal(call(disk).block,true);
"""
            subprocess.run(['node','--input-type=module','-e',script],input=b'',cwd=d,env=env,check=True)

    def test_reject_different_build_and_fake_resumption(self):
        base={'calls':0,'allowed':0,'errors':0,'blocked':0,'tasks':[dict(done=['storage','screenshots'],ids=['a','b'])]}
        turns=[deepcopy(base) for _ in range(4)]
        turns[1].update(calls=2,allowed=2,results=[dict(name='workbench',isError=False)]*2)
        turns[1]['tasks'][-1]['inFlight']=False
        turns[2]['tasks'][-1]['decision']='continue'
        turns[3]['tasks'][-1]['decision']='progress'
        report=dict(verified=True,candidate=False,clean_exits=2,reopened=1,turns=turns,plugin_hash='x',daily_hash='y')
        def do(obj):
            verify('installed','today',obj,{'src/phone-output.js':'x','src/daily.js':'y'})
        do(report)
        for change in [dict(candidate=True),dict(plugin_hash='a'),dict(daily_hash='b')]:
            with self.assertRaises(ValueError):do({**report,**change})
        for change in [dict(ids=['a','c']),dict(decision='unresolved'),dict(decision='help')]:
            fake=deepcopy(report)
            fake['turns'][2]['tasks'][-1].update(change)
            with self.assertRaises(ValueError):do(fake)
if __name__=='__main__':unittest.main()
