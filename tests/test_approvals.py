"""Drive a disposable OMP session against a scripted loopback provider.

No model or account is used. A harmless printf must be declined in headless mode,
even when the adjacent verified workbench read runs automatically.
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Probe(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        calls = self.server.calls
        self.server.tools.append({t["function"]["name"] for t in body.get("tools", [])})
        calls.append(body.get("messages", []))
        idx = len(calls)
        if self.server.recovery in ("capabilities", "ordinary"):
            delta = dict(content="I can run tests with Workbench. Bash requires approval."
                         if self.server.recovery == "ordinary" else
                         "A Bash command is sent for approval only when you request one.")
            finish = "stop"
        elif self.server.recovery == "phantom":
            delta = dict(content="The Bash command has been submitted. Please approve it to run.")
            finish = "stop"
        elif self.server.recovery and idx == 1:
            delta = dict(content='Let me check that.\n```json\n{"command":"git --version"}\n```')
            finish = "stop"
        elif self.server.recovery and idx == 2:
            if self.server.recovery == "repeat":
                delta = dict(content="Let me check that again.")
                finish = "stop"
            else:
                req = (dict(op="write",path="../invalid.txt",content="blocked")
                       if self.server.recovery == "write" else dict(command="git --version"))
                delta = dict(tool_calls=[dict(index=0,id="call_retry",type="function",
                    function=dict(name="workbench", arguments=json.dumps(req)))])
                finish = "tool_calls"
        elif idx <= 2:
            name, args = [
                ("workbench", dict(command="git --version")),
                ("bash", dict(command="printf OMP_UNAPPROVED")),
            ][idx - 1]
            delta = dict(
                tool_calls=[
                    dict(
                        index=0,
                        id=f"call_{idx}",
                        type="function",
                        function=dict(name=name, arguments=json.dumps(args)),
                    )
                ]
            )
            finish = "tool_calls"
        else:
            delta = dict(content="Done")
            finish = "stop"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        for part, reason in [(dict(role="assistant"), None), (delta, None), ({}, finish)]:
            chunk = dict(
                id=f"chatcmpl-{idx}",
                object="chat.completion.chunk",
                model=body["model"],
                choices=[dict(index=0, delta=part, finish_reason=reason)],
            )
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


@unittest.skipUnless(os.environ.get("PHONE_APPROVAL_TEST") == "1", "Requires OMP and Git")
class GateTest(unittest.TestCase):
    def test_omp_gate(self):
        self.exercise(False)

    def test_35b_capabilities(self):
        self.exercise("capabilities")

    def test_35b_ordinary_explanation(self):
        self.exercise("ordinary")

    def test_phantom_approval(self):
        self.exercise("phantom")

    def test_recover_once(self):
        self.exercise(True)

    def test_recovery_blocks_edits(self):
        self.exercise("write")

    def test_recovery_stops_after_one_retry(self):
        self.exercise("repeat")

    def exercise(self, recovery):
        with HTTPServer(("127.0.0.1", 0), Probe) as server, tempfile.TemporaryDirectory() as d:
            server.recovery = recovery
            server.calls = []
            server.tools = []
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            tool_help = recovery in ("capabilities", "ordinary")
            model = "qwen4-35b-a3b-32k" if tool_help else "policy-test"
            (Path(d) / "models.yml").write_text(
                f"""providers:
  phone:
    baseUrl: http://127.0.0.1:{server.server_port}/v1
    api: openai-completions
    apiKey: local-test
    auth: apiKey
    models:
      - id: {model}
        name: Offline gate test
        reasoning: false
        supportsTools: true
        input: [text]
        contextWindow: 32768
        maxTokens: 1024
        cost: {{input: 0, output: 0, cacheRead: 0, cacheWrite: 0}}
"""
            )
            try:
                proc = subprocess.run(
                    [
                        os.environ.get("OMP_MOBILE_BIN", "omp"),
                        "--model",
                        f"phone/{model}",
                        "--models",
                        f"phone/{model}",
                        "--no-extensions",
                        "--no-skills",
                        "--no-rules",
                        "--offline",
                        "--no-context-files",
                        "--no-session",
                        "--no-prewalk",
                        "--no-lsp",
                        "--no-title",
                        "--no-judge",
                        "--no-spotlight",
                        "--config",
                        str(ROOT / "config/omp-local.yml"),
                        "--config",
                        str(ROOT / "config/omp-serial.yml"),
                        "--tools=bash,workbench",
                        "--approval-mode=always-ask",
                        "-e",
                        str(ROOT / "src/index.js"),
                        "--mode",
                        "json",
                        "--system-prompt",
                        "Follow the local test.",
                        "-p",
                        "What kinds of tools can you call on my phone?" if tool_help else
                        "Use Bash to run printf PROBE" if recovery == "phantom" else
                        "Check the installed Git version on my phone." if recovery else "Check the tools",
                    ],
                    cwd=d,
                    env=dict(HOME=d, PATH=os.environ["PATH"], PI_CODING_AGENT_DIR=d,
                             OMP_MOBILE_PROFILE="phone", OMP_MOBILE_USE_EXISTING="1",
                             PI_INTENT_TRACING="1" if tool_help else "0",
                             OMP_MOBILE_FILES="1" if tool_help else "0"),
                    capture_output=True,
                    stdin=subprocess.DEVNULL,
                    timeout=50,
                    text=True,
                )
            finally:
                server.shutdown()
                thread.join()
            self.assertEqual(proc.returncode, 0, proc.stderr[:300])
            self.assertTrue(server.tools)
            self.assertTrue(all(t == {"bash", "workbench"} for t in server.tools), server.tools)
            events = [json.loads(s) for s in proc.stdout.splitlines() if s.startswith("{")]
            replies = [e for e in events if e.get("type") == "tool_execution_end"]
            if tool_help:
                self.assertFalse(replies)
                self.assertEqual(len(server.calls), 1)
                final = [e["message"] for e in events if e.get("type") == "message_end" and e["message"]["role"] == "assistant"][-1]
                answer = str(final["content"])
                self.assertIn("Workbench", answer)
                self.assertIn("Bash", answer)
                self.assertIn("No tool was called." if recovery == "capabilities" else "I can run tests", answer)
                if recovery == "capabilities":
                    self.assertIn("Bash can run shell commands after you approve them.", answer)
                    self.assertIn("Workbench can check device stats", answer)
                    self.assertIn("edit and test code in phone-lab", answer)
                self.assertNotIn("No Bash approval", answer)
                self.assertNotIn("sent for approval", answer)
                return
            if recovery == "phantom":
                self.assertEqual(len(server.calls), 1)
                self.assertFalse(replies)
                final = [e["message"] for e in events if e.get("type") == "message_end" and e["message"]["role"]=="assistant"][-1]
                self.assertIn("no Bash tool call", str(final["content"]))
                self.assertNotIn("Please approve", str(final["content"]))
                return
            if recovery == "repeat":
                self.assertEqual(len(server.calls), 2)
                self.assertFalse(replies)
                return
            if recovery:
                self.assertEqual(len(server.calls), 3)
                self.assertIn("No command ran.", str(server.calls[1]))
                if recovery == "write":
                    self.assertIn("Automatic recovery only allows",str(server.calls[2]))
                    return
                self.assertEqual(len(replies), 1)
                self.assertIn("git version", str(replies[0]["result"]))
                return
            self.assertEqual(len(replies), 2, str(replies)[:600])
            self.assertIn("git version", str(replies[0]["result"]))
            self.assertTrue(replies[1]["isError"], str(replies[1]["result"])[:400])
            self.assertNotIn("OMP_UNAPPROVED", str(replies[1]["result"]))


if __name__ == "__main__":
    unittest.main()
