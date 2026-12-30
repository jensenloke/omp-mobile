"""Local scripted PTY only. The mock process never reaches a model or device."""
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import time_ui as t
r = t.r

CHILD = r'''
import json, os, time, sys
from pathlib import Path
os.chdir(os.environ["FIXTURE"])
a = Path("agent")
s = a / "sessions"
s.mkdir()
def row(kind, **kw):
    with (s/"test.jsonl").open("a") as fh:
        print(json.dumps(dict(type=kind, **kw)), file=fh)
def event(kind):
    with (a/"events").open("a") as fh:
        print(kind, file=fh)
def msg(role, content, **kw):
    if role == "assistant":
        kw.update(model="qwen4-35b-a3b-32k", provider="phone")
    row("message", message=dict(role=role, content=content, **kw))
row("session", id="ebef9bab-1cf1-41da-ad55-7df012ede542")
event("ready")
print("35B Qwen 32k", flush=True)
answer = "82% charged · charging\nAndroid battery health good."
for line in sys.stdin:
    line = line.strip()
    if line == "/phone":
        print("Profile phone · /phone battery · /phone storage", flush=True)
        continue
    if line == "/exit":
        break
    if line == "/phone battery":
        print(answer, flush=True)
        continue
    if line == "deny":
        print("Allow this command?", flush=True)
        if sys.stdin.readline():
            Path(os.environ["UNEXPECTED"]).write_text("approved")
        continue
    msg("user", line)
    event("provider")
    event("allowed")
    cmd = dict(command="termux-battery-status")
    msg("assistant", [dict(type="toolCall", name="workbench", arguments=cmd, id="synthetic")], stopReason="toolUse")
    msg("toolResult", json.dumps(dict(percentage=82, private="private-value")),
        isError=False, toolName="workbench", toolCallId="synthetic")
    row("custom", customType="mobile-task-v1", data=dict(ready=True, state="complete",
        inFlight=False,tasks=["battery"],done=["battery"],ids=["synthetic"],
        decision="battery",source="minilm+qwen"))
    time.sleep(.15)
    print(answer.replace("82%", "29%") if line == "lie" else answer, flush=True)
    msg("assistant",answer,stopReason="stop")
    event("end")
'''


class TestTiming(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.prefix = Path(temp.name)
        self.root = self.prefix / "var/lib/proot-distro/containers/debian/rootfs/home/jensen"
        self.plugin = self.root / ".local/share/omp-daily-111111111111/src"
        self.plugin.mkdir(parents=True)
        (self.plugin / "daily.js").write_text("mock")
        launcher = self.root / ".local/bin/omp-phone"
        launcher.parent.mkdir()
        launcher.write_text('mobile="$HOME/.local/share/omp-mobile"\n'
                            'mobile="$HOME/.local/share/omp-daily-111111111111"\n')
        self.script = self.prefix / "child.py"
        self.script.write_text(CHILD)
        self.indicator = self.prefix / "unexpected"
        self.original = r.command

    def run_case(self, prompt=t.DEFAULT, slash=False):
        args = SimpleNamespace(prompt=prompt, slash=slash, timeout=9, plugin_dir=None)
        def mock(loc, dispatch, sid, allow, proxy):
            os.environ["FIXTURE"] = str(self.root / loc.relative_to(r.HOME))
            self.assertEqual(allow, [] if slash else [t.BATTERY])
            return [sys.executable, "-IB", str(self.script),
                    *self.original(loc, dispatch, sid, allow, proxy)]
        with patch.dict(os.environ, PREFIX=str(self.prefix), UNEXPECTED=str(self.indicator)), \
                patch.object(r, "safe"), patch.object(r, "command", mock):
            return t.measure(args)

    def test_integrity_and_timing(self):
        result = self.run_case()
        self.assertTrue(result["verified"])
        self.assertGreaterEqual(result["enter_to_visible_s"], .14)
        self.assertGreater(result["input_to_visible_s"], result["enter_to_visible_s"] + .25)
        self.assertGreater(result["replay_elapsed_s"], result["input_to_visible_s"] + 1.3)
        self.assertEqual(result["receipts"], 1)
        for secret in ("private-value", "82%", t.DEFAULT):
            self.assertNotIn(secret, json.dumps(result))

    def test_slash(self):
        result = self.run_case(slash=True)
        self.assertTrue(result["verified"])
        self.assertEqual(result["attempted_provider_requests"], 0)
        self.assertEqual(result["source"], "slash")

    def test_wrong_render(self):
        with self.assertRaises(r.Failure) as failure:
            self.run_case("lie")
        self.assertIn("disagrees", str(failure.exception))

    def test_never_approves(self):
        with self.assertRaises(r.Failure) as failure:
            self.run_case("deny")
        self.assertIn("approval surfaced", str(failure.exception))
        self.assertFalse(self.indicator.exists())

    def test_reject_multiline(self):
        with self.assertRaises(r.Failure):
            self.run_case("hi\n/exit")


if __name__ == "__main__":
    unittest.main()
