"""Drives experiments/files/converse.py against a stand-in for proot and OMP."""
import contextlib, io, os, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/files"))
import converse

# Maps the bound guest folder back to the host run and starts the stand-in.
PROOT = """
import os,sys
args=sys.argv[1:]
binds=dict(reversed(a.split(':',1)) for a,b in zip(args[1:],args) if b=='--bind')
cmd=args[args.index('--')+1:]
if cmd[0]=='/usr/bin/python3': sys.exit(0)
run=binds['/home/jensen/next-files-run']
env=dict(os.environ)
for item in cmd[1:]:
    if '=' not in item: break
    k,v=item.split('=',1)
    env[k]=v.replace('/home/jensen/next-files-run',run)
os.execvpe(sys.argv_node,[sys.argv_node,sys.argv_stub,run],env)
"""


@unittest.skipUnless(shutil.which("node"), "needs node")
class Converse(unittest.TestCase):
    def test_six_conversations_against_the_stub(self):
        with tempfile.TemporaryDirectory() as name:
            proot = Path(name) / "proot.py"
            proot.write_text(PROOT.replace("sys.argv_node", repr(shutil.which("node"))).replace(
                "sys.argv_stub", repr(str(ROOT / "tests/stub_omp.mjs"))))
            out = io.StringIO()
            with patch.object(converse, "DEBIAN", [sys.executable, str(proot)]), \
                    patch.object(converse, "OUT", Path(name)), \
                    patch.object(converse, "cool", lambda: 30), contextlib.redirect_stdout(out):
                passed = [converse.conversation("/unused", key) for key in "ABCDEF"]
            self.assertEqual(passed, [True] * 6, out.getvalue())

    def test_a_wrong_expectation_fails(self):
        with self.assertRaises(AssertionError):
            converse.check(False, "x")
        self.assertFalse(converse.selected(b"\xe2\x9d\xaf cancel\r\n  read", b"read"))

    def test_launcher_rewrite(self):
        with tempfile.TemporaryDirectory() as name:
            source, out = Path(name) / "omp-phone", Path(name) / "copy"
            source.write_text('#!/bin/sh\nmobile="a"\n  mobile="b"\nexec omp\n')
            code = converse.LAUNCHER.replace("/home/jensen/.local/bin/omp-phone", str(source))
            with patch.object(sys, "argv", ["-c", "/x y/plugin", str(out)]):
                exec(code, {})
            self.assertEqual(out.read_text().count("mobile='/x y/plugin'"), 2)
            self.assertIn("exec omp", out.read_text())


if __name__ == "__main__":
    unittest.main()
