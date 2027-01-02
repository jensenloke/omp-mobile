import base64
import subprocess
import json
import subprocess
import os
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/vision"))
import phone_probe as probe
import vision_look as look


FAKE = """
import json, os, socketserver, sys, time
from http.server import BaseHTTPRequestHandler

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body):
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self): self.send(b"ok")
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if {hang}: time.sleep(30)
        text = {reply!r} and json.dumps(dict(argv=sys.argv, body=body))
        self.send(json.dumps(dict(choices=[dict(message=dict(content=text))])).encode())

socketserver.UnixStreamServer(sys.argv[sys.argv.index("--host") + 1], Handler).serve_forever()
"""


class VisionLookTests(unittest.TestCase):
    def setUp(self):
        # Unix socket paths are short, and the macOS default temporary folder is not.
        short = patch.object(tempfile, "tempdir", "/tmp")
        short.start()
        self.addCleanup(short.stop)
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.dir = Path(scratch.name).resolve()
        self.started, start = [], subprocess.Popen

        def recorded(*args, **kw):
            self.started.append(start(*args, **kw))
            return self.started[-1]
        record = patch.object(look.subprocess, "Popen", recorded)
        record.start()
        self.addCleanup(record.stop)
        (self.dir / "bin").mkdir()
        self.projector = self.dir / "mmproj.gguf"
        self.projector.write_bytes(b"x")
        self.picture = self.dir / "a.png"
        self.picture.write_bytes(probe.png(probe.square))
        self.env = {look.PROJECTOR_ENV: str(self.projector), "PATH": os.environ["PATH"]}

    def model(self, reply="echo", hang=False):
        """A stand-in llama-server on the requested Unix socket. It echoes what it was given."""
        binary = self.dir / "bin/llama-server"
        binary.write_text(f"#!{sys.executable}\n" + FAKE.format(reply=reply, hang=hang))
        binary.chmod(0o700)

    def ask(self, **kw):
        kw.setdefault("environ", self.env)
        return look.look(self.dir, kw.pop("path", self.picture), "What is this?", **kw)

    def assert_model_gone(self):
        # The process itself, not a file it writes: a slow start may be stopped before that.
        self.assertTrue(self.started)
        for process in self.started:
            with self.assertRaises(ProcessLookupError):
                os.kill(process.pid, 0)

    def test_off_by_default_and_never_starts_a_process(self):
        with patch.object(look.subprocess, "Popen", side_effect=AssertionError):
            with self.assertRaisesRegex(look.VisionError, "off"):
                self.ask(environ={})

    def test_rejects_bad_pictures_before_any_process(self):
        link = self.dir / "link.png"
        link.symlink_to(self.picture)
        text = self.dir / "notes.png"
        text.write_text("not a picture")
        wide = self.dir / "wide.png"
        head = bytearray(probe.png(probe.square))
        head[16:20] = (9000).to_bytes(4, "big")
        wide.write_bytes(head)
        with patch.object(look.subprocess, "Popen", side_effect=AssertionError):
            for path in (self.dir / "absent.png", link, text, wide, self.dir):
                with self.assertRaises(look.VisionError):
                    self.ask(path=path)
            with patch.object(look, "MAX_BYTES", 16), self.assertRaisesRegex(look.VisionError, "16 MiB"):
                self.ask()

    def test_one_local_picture_reaches_one_private_socket(self):
        self.model()
        got = json.loads(self.ask())
        argv, content = got["argv"], got["body"]["messages"][0]["content"]
        self.assertTrue(argv[argv.index("--host") + 1].endswith(".sock"))
        self.assertFalse([a for a in argv if "://" in a or a in ("-hf", "-mu", "--model-url", "--port")])
        self.assertEqual([p["type"] for p in content], ["image_url", "text"])
        sent = content[0]["image_url"]["url"].split(",", 1)
        self.assertEqual(sent[0], "data:image/png;base64")
        self.assertEqual(base64.b64decode(sent[1]), self.picture.read_bytes())
        self.assert_model_gone()

    def test_timeout_and_cancel_kill_the_model(self):
        self.model(hang=True)
        with self.assertRaisesRegex(look.VisionError, "timed out"):
            self.ask(timeout=1)
        self.assert_model_gone()

        def cancel(*_):
            raise KeyboardInterrupt

        previous = signal.signal(signal.SIGALRM, cancel)
        self.addCleanup(signal.signal, signal.SIGALRM, previous)
        signal.alarm(1)
        started = time.monotonic()
        with self.assertRaises(KeyboardInterrupt):
            self.ask(timeout=20)
        self.assertLess(time.monotonic() - started, 5)
        self.assert_model_gone()

    def test_failure_is_not_replaced_by_anything(self):
        self.model(reply="")
        with self.assertRaisesRegex(look.VisionError, "nothing"):
            self.ask()
        binary = self.dir / "bin/llama-server"
        binary.write_text("#!/bin/sh\nexit 3\n")
        with self.assertRaisesRegex(look.VisionError, "failed to start"):
            self.ask()


class ProbeTests(unittest.TestCase):
    def test_pairs_share_a_question_and_differ_in_picture_and_answer(self):
        cases = probe.cases()
        self.assertEqual(len(cases), 12)
        for i in range(0, 12, 3):
            a, b, missing = cases[i:i + 3]
            self.assertEqual({a["question"], b["question"]}, {missing["question"]})
            self.assertNotEqual(a["data"], b["data"])
            self.assertFalse(set(a["right"]) & set(b["right"]))
            self.assertIsNone(missing["data"])
            self.assertEqual(look.dimensions(a["data"]), (probe.SIZE, probe.SIZE))

    def test_a_blind_model_cannot_pass(self):
        rows = [dict(picture=True, correct=probe.correct("Red.", c["right"], c["wrong"]))
                for c in probe.cases() if c["data"]]
        self.assertFalse(probe.verdict(rows)["sees_pictures"])
        self.assertFalse(probe.correct("red or blue", ("red",), ("blue",)))

    def test_start_guard(self):
        for temp, free in ((38.6, 4000), (30.0, 1499)):
            with patch.object(probe, "temperature", return_value=temp), \
                    patch.object(probe, "available_mib", return_value=free), self.assertRaises(RuntimeError):
                probe.guard(probe.MAX_START_C)


class Limits(unittest.TestCase):
    def test_a_large_picture_is_capped_before_encoding(self):
        args = look.command(Path("/models"), "/models/mmproj.gguf", "/tmp/s")
        self.assertEqual(args[args.index("--image-max-tokens") + 1], "1024")

    def test_the_picture_encoder_runs_on_the_npu(self):
        args = look.command(Path("/models"), "/models/mmproj.gguf", "/tmp/s")
        self.assertEqual(args[args.index("--mmproj-device") + 1], "HTP0")
        self.assertNotIn("--no-mmproj-offload", args)

if __name__ == "__main__":
    unittest.main()
