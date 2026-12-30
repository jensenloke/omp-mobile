"""Exercise the generated handler in memory, with a synthetic phone and a stubbed read."""
from contextlib import redirect_stderr, redirect_stdout
from http.client import HTTPMessage
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
import io
from types import SimpleNamespace as NS
RUNTIME = HERE.parents[1] / "runtime"
sys.path.insert(0, str(RUNTIME))
import patch_battery as gen
if __name__ != "__main__" or len(sys.argv) != 2:
    raise unittest.SkipTest("Pass the audited adapter path to this standalone test")
BASE_FILE = Path(sys.argv.pop()).resolve()
CANDIDATE = BASE_FILE.read_bytes()
def load(path, source=None):
    module = NS(__name__=path.stem, __file__=str(path))
    exec(compile(source if source is not None else path.read_bytes(), str(path), "exec"), vars(module))
    return module


def adapter(source, workbench=RUNTIME):
    # Stub all hardware, queue and file services. Use the actual command allowlists.
    stubs = dict(
        phone=NS(WINDOWS=["32k"], LOCAL=False), device=NS(),
        npu=NS(MODEL="npu", PHONE_MODEL="npu-phone"), mobi=NS(REPLY=128),
        inference_queue=NS(InferenceQueue=lambda _: None),
        workspace=NS(Workspace=None, WorkspaceError=ValueError),
        inventory=NS(apps=None), file_search=NS(find=None, extract=None),
    )
    with patch.dict(sys.modules, stubs), patch.object(sys, "path", list(sys.path)):
        sys.modules["workbench"] = load(workbench / "workbench.py")
        return load(BASE_FILE, source)


def request(args):
    return {
        "model": "qwen4-35b-a3b-fast", "messages": [{"role": "user", "content": "Synthetic request"}],
        "tool_choice": "required", "tools": [{"type": "function", "function": {
            "name": "workbench", "description": "Perform the requested read-only lookup once.",
            "parameters": {"type": "object", "additionalProperties": False, "required": list(args),
                           "properties": {k: {"type": "string", "enum": [v]} for k, v in args.items()}},
        }}],
    }


def post(api, payload):
    # Exercise the actual HTTP parser, direct response, and SSE formatter in memory.
    body = json.dumps(payload).encode()
    handler = object.__new__(api.Handler)
    handler.path = "/v1/chat/completions"
    handler.headers = {"Content-Length": str(len(body)), "Authorization": "fixture"}
    handler.server = NS(bearer=b"fixture")
    handler.rfile, handler.wfile = io.BytesIO(body), io.BytesIO()
    status = []
    handler.send_response = status.append
    handler.send_header = lambda *_: None
    handler.end_headers = lambda: None
    handler.do_POST()
    assert status == [200], (status, handler.wfile.getvalue())
    data = handler.wfile.getvalue()
    if not payload.get("stream"):
        return json.loads(data)["choices"][0]["message"]
    lines = data.splitlines()
    assert lines[-2] == b"data: [DONE]"
    chunks = [json.loads(line[6:])["choices"][0] for line in lines if line.startswith(b"data: {")]
    assert chunks[-1]["finish_reason"] == "tool_calls"
    return next(chunk["delta"] for chunk in chunks if "tool_calls" in chunk["delta"])


PATCHED = gen.patched(CANDIDATE)
PATH = "/v1/omp/battery"
BUILTIN = {"percentage": 27, "temperature": 33.2, "status": "CHARGING",
           "plugged": "PLUGGED_AC", "health": "GOOD"}
RAW = dict(BUILTIN, present=True, extra="synthetic-private", current=2323)
HEADERS = {"Authorization": "fixture", "Content-Type": "application/json",
           "Content-Length": "2", "X-OMP-Battery": "1"}


class TestNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = adapter(PATCHED)
        cls.api.phone.LOCAL = True

    def exchange(self, code, *, path=PATH, get=False, body=b"{}", source=None,
                 headers=None, duplicate=None, local=True, host="127.0.0.1", reads=0):
        h = object.__new__(self.api.Handler)
        h.path, h.client_address = path, (host, 12345)
        h.headers = HTTPMessage()
        for key, value in (HEADERS if headers is None else headers).items():
            h.headers[key] = value
        if duplicate:
            h.headers[duplicate] = HEADERS[duplicate]
        h.server = SimpleNamespace(bearer=b"fixture")
        h.rfile, h.wfile = BytesIO(body), BytesIO()
        status, sent = [], {}
        h.send_response, h.send_header = status.append, sent.__setitem__
        h.end_headers = lambda: None
        output = StringIO()
        with patch.object(self.api.phone, "LOCAL", local), \
                patch.object(self.api.workbench, "read_command") as read, \
                redirect_stdout(output), redirect_stderr(output):
            if isinstance(source, BaseException):
                read.side_effect = source
            else:
                read.return_value = json.dumps(RAW) if source is None else source
            (h.do_GET if get else h.do_POST)()
        self.assertEqual(status, [code])
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(read.call_count, reads)
        if reads:
            read.assert_called_once_with("termux-battery-status", timeout=6)
        if path == PATH:
            self.assertEqual(sent["Cache-Control"], "no-store")
        self.assertEqual(sent["Content-Type"], "application/json")
        raw = h.wfile.getvalue()
        self.assertEqual(sent["Content-Length"], str(len(raw)))
        self.assertNotIn(b"synthetic-private", raw)
        self.assertNotIn(b"fixture", raw)
        result = json.loads(raw)
        if code != 200:
            self.assertEqual(set(result), {"error"})
        return result

    def test_authenticated_fresh_allowlisted_read(self):
        self.assertEqual(self.exchange(200, reads=1), BUILTIN)
        for percentage, status, plugged in [(0, "DISCHARGING", "UNPLUGGED"), (100, "FULL", "PLUGGED_USB")]:
            data = dict(BUILTIN, percentage=percentage, status=status, plugged=plugged)
            self.assertEqual(self.exchange(200, source=json.dumps(data), reads=1), data)

    def test_auth_opt_in_and_loopback(self):
        self.exchange(401, headers={})
        self.exchange(401, headers=dict(HEADERS, Authorization="bad"))
        self.exchange(404, local=False)
        self.exchange(404, host="192.0.2.1")
        self.exchange(404, get=True)
        self.exchange(404, path=PATH + "?read=anything")
        for key in HEADERS:
            with self.subTest(key=key):
                self.exchange(400, duplicate=key)
                if key != "Authorization":
                    self.exchange(400, headers={k: v for k, v in HEADERS.items() if k != key})
        for key, value in [("Content-Type", "text/plain"), ("Transfer-Encoding", "chunked"),
                           ("Content-Encoding", "gzip"), ("X-OMP-Battery", "0"), ("Content-Length", "02")]:
            self.exchange(400, headers={**HEADERS, key: value})

    def test_only_literal_empty_object(self):
        for body in (b"", b"[]", b"1 ", b"{ }", b"{}\n", b'{"command":"termux-battery-status"}'):
            with self.subTest(size=len(body)):
                self.exchange(400, body=body, headers={**HEADERS, "Content-Length": str(len(body))})

    def test_bad_native_results(self):
        for invalid in ("", "null", "[]", "{} {}", "{", " " * 9000, b"{}",
                        '{"percentage":20,' + json.dumps(RAW)[1:],
                        OSError("synthetic-private"), subprocess.TimeoutExpired("synthetic-private", 6)):
            self.exchange(503, source=invalid, reads=1)
        for key in BUILTIN:
            self.exchange(503, source=json.dumps({k:v for k,v in RAW.items() if k != key}), reads=1)
        for key, values in {
            "present": [False, 0, 1, None], "error": [None, "synthetic-private"],
            "percentage": [True, -1, 101, 30.5, None, float("nan"), "70", []],
            "temperature": [False, -90, 200, float("inf"), float("nan"), "33"],
            "status": ["", None, "BAD", [], "synthetic-private"],
            "health": ["", None, "GOOD\n", "MALFORMED"],
            "plugged": ["", "PLUGGED", "USB", None, {}, False],
        }.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    self.exchange(503, source=json.dumps({**RAW, key: value}), reads=1)

    def test_existing_routes_and_integrity(self):
        restored = PATCHED.replace(gen.FEATURE, b"").replace(gen.DISPATCH, b"").replace(gen.NO_STORE, b"")
        self.assertEqual(restored, CANDIDATE)
        self.assertEqual(CANDIDATE, BASE_FILE.read_bytes())
        for drift in (b"", PATCHED, CANDIDATE+b"\n"):
            with self.assertRaises(ValueError):
                gen.patched(drift)
        with patch.object(self.api.workbench, "read_command", side_effect=AssertionError):
            for args in ({"command":"termux-battery-status"}, {"op":"phone_review","query":"screenshots"}):
                msg = post(self.api, request(args))
                self.assertEqual(json.loads(msg["tool_calls"][0]["function"]["arguments"]), args)

    def test_new_file_only(self):
        with TemporaryDirectory(dir=HERE) as name:
            source, dest = Path(name) / "source.py", Path(name) / "dest.py"
            source.write_bytes(CANDIDATE)
            cmd = [sys.executable, "-IB", gen.__file__, str(source)]
            subprocess.run(cmd+[str(dest)], check=True, capture_output=True, timeout=10)
            for existing in (source, dest):
                self.assertNotEqual(subprocess.run(cmd+[str(existing)], capture_output=True, timeout=10).returncode, 0)
            self.assertEqual(source.read_bytes(), CANDIDATE)
            self.assertEqual(dest.read_bytes(), PATCHED)


if __name__ == "__main__":
    unittest.main()
