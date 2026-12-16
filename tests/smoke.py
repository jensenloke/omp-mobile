"""Exercise stock OMP against a disposable loopback-only OpenAI fixture."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
seen = []
script = [{"op":"list","path":"."}]


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(404)
        self.end_headers()

    def log_message(self, *args):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append(req)
        action = script.pop(0) if script else "MOBILE_OK"
        if isinstance(action, dict):
            delta = {"role": "assistant", "tool_calls": [{
                "index": 0, "id": f"call_{len(seen)}", "type": "function",
                "function": {"name": "workbench", "arguments": json.dumps(action)}
            }]}
        else:
            delta = {"role": "assistant", "content": action}
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for content, stop in [(delta, None), ({}, "tool_calls" if "tool_calls" in delta else "stop")]:
            chunk = {"id": "test", "object": "chat.completion.chunk", "model": "fixture",
                     "choices": [{"index": 0, "delta": content, "finish_reason": stop}]}
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


with tempfile.TemporaryDirectory() as home, ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    lab = Path(home) / "projects" / "phone-lab"
    lab.mkdir(parents=True)
    (lab / "unique_fixture.py").touch()
    inventory = Path(home) / ".local/state/omp-mobile/installed-apps.json"
    inventory.parent.mkdir(parents=True)
    inventory.write_text(json.dumps({"time": 1704067200, "apps": [
        {"name": "Gallery", "id": "org.example.gallery"}, {"name": "Maps", "id": "org.example.maps"}]}))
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
    assert {t["function"]["name"] for t in seen[0]["tools"]} == {"workbench"}, str(seen[0])[:350]
    assert seen[0]["tool_choice"] == "required"
    assert "tools" not in seen[1]
    assert "unique_fixture.py" in json.dumps(seen[1]["messages"])
    assert "unique_fixture.py" in output and "MOBILE_OK" not in output, output
    def ask(prompt, actions):
        seen.clear()
        script.extend(actions)
        return run(str(ROOT / "bin" / "omp-mobile"), "local", "-p", prompt)

    guessed = ask("List phone-lab", ["It contains guessed.py", {"op":"list","path":"."}, "wrong.txt"])
    assert "unique_fixture.py" in guessed and "guessed.py" not in guessed and "wrong.txt" not in guessed
    assert len(seen) == 3 and seen[1]["tool_choice"] == "required"
    print("Recovered one prose-only guess and used the verified listing")

    missed = ask("List phone-lab", ["guess.py", "still-guessing.py"])
    assert len(seen) == 2 and "couldn't verify" in missed and ".py" not in missed
    blocked = ask("List phone-lab", [{"op":"write","path":"oops.py","content":"bad"}, "success"])
    assert "couldn't verify" in blocked and len(seen) == 2 and not (lab / "oops.py").exists()
    assert "tools" not in seen[-1]
    print("Rejected unverified claims and blocked a write during a read")

    ask("Which apps do I have installed? Tell me when the inventory was last updated.",
        [{"op":"apps", "query":"--count"}])
    assert len(seen) == 2
    apps = seen[-1]["messages"][-1]["content"]
    assert "2024-01-01" in apps and "(not live). 2 entries." in apps, apps[:120]
    print("Broad inventory request returned a dated count")

    prompt = "Create a Python function in phone-lab, write a unit test and run it."
    src = {"op":"write","path":"inc.py","content":"def inc(n): return n + 1"}
    prose = 'Next I will write the tests. {"op":"write","path":"bad.py","content":"bad"}'
    suite = {"op":"write","path":"test_inc.py","content":
             "import unittest, inc\nclass Test(unittest.TestCase):\n    def test_inc(self): self.assertEqual(inc.inc(1),2)"}
    listing = {"op":"list","path":"."}
    skipped = ask(prompt, [prose])
    assert len(seen) == 1 and "no tests ran" in skipped and not (lab / "bad.py").exists()
    reply = ask(prompt, [listing, src, prose, suite, {"op":"test","path":"test_inc.py"}])
    assert len(seen) == 6, len(seen)
    assert "Reply with only" in str(seen[0]["messages"])
    assert prompt in str(seen[1]["messages"])
    assert "op=write path=test_inc.py" in str(seen[3]["messages"])
    assert not (lab / "bad.py").exists()
    assert (lab / "test_inc.py").read_text() == suite["content"]
    if sys.platform.startswith("linux"):
        assert "test_inc.py ran 1 test successfully." in reply, reply[:200]
        assert "tools" not in seen[-1]
        assert seen[-1]["messages"][-1]["content"] == "Reply with only test_inc.py ran 1 test successfully."
    else:
        report = json.loads(seen[-1]["messages"][-1]["content"])
        assert not report["ok"] and "requires Linux" in report["error"], report
    print("Recovered missing test tool call and verified isolated runner result")

    ask(prompt, [listing, dict(src, path="other.py"), prose, dict(suite, path="wrong.py")])
    assert len(seen) == 5 and "Recovery is limited" in str(seen[-1]["messages"])
    assert not (lab / "wrong.py").exists()
    print("Blocked a different target on retry")
    (lab / "test_keep.py").write_text("previous work")
    ask(prompt, [listing, dict(src, path="keep.py"), prose, dict(suite, path="test_keep.py"),
                 {"op":"test","path":"test_keep.py"}])
    assert (lab / "test_keep.py").read_text() == "previous work"
    assert len(seen) == 6 and "Recovery is limited" in str(seen[-1]["messages"])
    print("Preserved existing test and blocked execution after failed write")
    server.shutdown()
    print("Installed plugin, tool execution, result delivery and final answer passed")
