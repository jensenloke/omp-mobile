"""Exercise stock OMP against a disposable loopback-only OpenAI fixture."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
seen = []


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(404)
        self.end_headers()

    def log_message(self, *args):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append(req)
        first = len(seen) == 1
        delta = {"role": "assistant", "content": "MOBILE_OK"}
        if first:
            delta = {"role": "assistant", "tool_calls": [{
                "index": 0, "id": "call_01", "type": "function",
                "function": {"name": "workbench", "arguments": '{"op":"list","path":"."}'}
            }]}
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for content, stop in [(delta, None), ({}, "tool_calls" if first else "stop")]:
            chunk = {"id": "test", "object": "chat.completion.chunk", "model": "fixture",
                     "choices": [{"index": 0, "delta": content, "finish_reason": stop}]}
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


with tempfile.TemporaryDirectory() as home, ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    lab = Path(home) / "projects" / "phone-lab"
    lab.mkdir(parents=True)
    (lab / "unique_fixture.py").touch()
    env = dict(HOME=home, PATH=os.environ["PATH"], PI_CODING_AGENT_DIR=home + "/agent",
               OMP_MOBILE_MODEL="fixture", OMP_MOBILE_PORT=str(server.server_port),
               OMP_MOBILE_BIN=os.environ.get("OMP_MOBILE_BIN", shutil.which("omp") or "omp"))
    def run(*args):
        result = subprocess.run(args, env=env, cwd=home, stdin=subprocess.DEVNULL,
                                text=True, capture_output=True, timeout=60)
        print(result.stdout[:600], result.stderr[:600], flush=True)
        result.check_returncode()
        return result.stdout

    run(env["OMP_MOBILE_BIN"], "plugin", "install", str(ROOT))
    assert "omp-mobile" in run(env["OMP_MOBILE_BIN"], "plugin", "list")
    output = run(str(ROOT / "bin" / "omp-mobile"), "local", "-p", "List phone-lab")
    assert len(seen) == 2 and all(r["model"] == "fixture" for r in seen)
    assert {t["function"]["name"] for t in seen[0]["tools"]} == {"workbench", "bash"}
    assert "unique_fixture.py" in json.dumps(seen[1]["messages"])
    assert "MOBILE_OK" in output
    server.shutdown()
    print("Installed plugin, tool execution, result delivery and final answer passed")
