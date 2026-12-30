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

class TestGuard(unittest.TestCase):
    def test_cooling_suspends_before_next_input(self):
        from unittest.mock import patch
        status=[json.dumps(dict(percentage=80,temperature=t)).encode() for t in [39.1,39,38.5]]
        with TemporaryDirectory() as td,patch.object(r.subprocess,'check_output',side_effect=status),patch.object(r.time,'sleep') as sleep,patch.object(Path,'read_text',return_value='MemAvailable: 3200000 kB'):
            r.safe(Path(td))
            self.assertEqual(sleep.call_count,2)

    def test_wait_for_busy_inference_lock(self):
        from unittest.mock import patch
        status=json.dumps(dict(percentage=50,temperature=32)).encode()
        with TemporaryDirectory() as td,patch.object(r.subprocess,'check_output',return_value=status),patch.object(Path,'read_text',return_value='MemAvailable: 3000000 kB'),patch.object(r.time,'sleep') as pause:
            (Path(td)/'inference.lock').touch()
            with patch.object(r.fcntl,'flock',side_effect=[BlockingIOError(),None]):
                r.safe(Path(td))
            pause.assert_called_once_with(15)

    def test_no_override_for_insufficient_power(self):
        from unittest.mock import patch
        status=json.dumps(dict(percentage=19,temperature=32)).encode()
        with TemporaryDirectory() as td,patch.object(r.subprocess,'check_output',return_value=status),patch.object(Path,'read_text',return_value='MemAvailable: 3200000 kB'):
            with self.assertRaises(r.Failure):r.safe(Path(td))

if __name__=='__main__':unittest.main()
