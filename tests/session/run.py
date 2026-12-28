"""Exercise OMP journal persistence with the checked-out plugin and a local scripted provider."""

import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
from socketserver import StreamRequestHandler, ThreadingTCPServer
import subprocess
import tempfile
import threading
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
MODEL = "qwen4-35b-a3b-32k"
GUARDED = "A Bash command is sent for approval only when you request one."
ANSWER = "I can run tests with Workbench. Bash requires approval."
TIMEOUT = "session lease claim timed out"


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def text(message):
    body = message["content"]
    if isinstance(body, str):
        return body
    return "".join(part["text"] for part in body if part["type"] == "text")


@contextmanager
def serve(server):
    with server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        calls = self.server.calls
        calls.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        delta, finish = {"content": self.server.reply}, "stop"
        if self.server.marker and len(calls) == 1:
            command = "printf TEST > " + self.server.marker.name
            function = {"name": "bash", "arguments": json.dumps({"command": command})}
            delta = {"tool_calls": [{"index": 0, "id": "deny", "type": "function", "function": function}]}
            finish = "tool_calls"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        for part, reason in [({"role": "assistant"}, None), (delta, None), ({}, finish)]:
            chunk = {"id": f"chatcmpl-{len(calls)}", "object": "chat.completion.chunk", "model": MODEL,
                     "choices": [{"index": 0, "delta": part, "finish_reason": reason}]}
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


class StalledLease(StreamRequestHandler):
    """Advertise the session service and leave listener registration unanswered."""

    def send(self, body):
        self.wfile.write(json.dumps(body).encode() + b"\n")

    def handle(self):
        self.connection.settimeout(60)
        try:
            hello = json.loads(self.rfile.readline(32768))
            if hello.get("token") != self.server.token:
                return
            daemon = {"pid": os.getpid(), "build": hello["client"]["build"], "startedAt": int(time.time()*1000)}
            self.send({"v": 1, "daemon": daemon, "caps": {"session-leases": 1}})
            while line := self.rfile.readline(65536):
                msg = json.loads(line)
                if (msg.get("op"), msg.get("module"), msg.get("method")) == ("call", "session-leases", "listen"):
                    self.server.waits.append(time.monotonic())
                else:
                    self.send({"id": msg["id"], "ok": False, "error": "Inactive in fixture"})
        except (ConnectionError, TimeoutError):
            return


class Session:
    def __init__(self, home, provider):
        self.provider = provider
        self.work, self.journals, self.daemon = home / "work", home / "journals", home / "daemon"
        for folder in (self.work, self.journals, self.daemon):
            folder.mkdir()
        self.env = dict(HOME=str(home), PATH=os.environ["PATH"], PI_CODING_AGENT_DIR=str(home),
                        OMP_DAEMON_DIR=str(self.daemon), TMPDIR=str(home), OMP_MOBILE_PROFILE="phone",
                        OMP_MOBILE_USE_EXISTING="1", OMP_MOBILE_FILES="1")
        (home / "models.yml").write_text(f"""providers:
  phone:
    baseUrl: http://127.0.0.1:{provider.server_port}/v1
    api: openai-completions
    apiKey: local-test
    auth: apiKey
    models:
      - id: {MODEL}
        name: Scripted journal test
        reasoning: false
        supportsTools: true
        input: [text]
        contextWindow: 32768
        maxTokens: 1024
        cost: {{input: 0, output: 0, cacheRead: 0, cacheWrite: 0}}
""")
        self.journal = self.session_id = None
        self.history = []

    def execute(self, binary, args, **env):
        return subprocess.run([binary, *args], env={**self.env, **env}, cwd=self.work,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=75)

    def version(self, binary):
        proc = self.execute(binary, ["--version"])
        proc.check_returncode()
        return proc.stdout.strip().removeprefix("omp/")

    @staticmethod
    def flags():
        return ["--model", "phone/" + MODEL, "--models", "phone/" + MODEL, "--offline",
                "--no-extensions", "--no-skills", "--no-rules", "--no-context-files", "--no-prewalk",
                "--no-lsp", "--no-title", "--no-judge", "--no-spotlight", "--thinking=off",
                "--config", ROOT / "config/omp-local.yml", "--config", ROOT / "config/omp-serial.yml",
                "--tools=bash,workbench", "--approval-mode=always-ask", "-e", ROOT / "src/index.js",
                "--system-prompt", "Follow the local journal fixture."]

    def turn(self, binary, prompt, reply, *, deny=False, stall=None, expect_loss=False):
        provider = self.provider
        provider.calls, provider.reply = [], reply
        provider.marker = self.work / ("denied_" + uuid4().hex) if deny else None
        flags = [*self.flags(), "--mode", "json"]
        flags.extend(["--no-session"] if deny else ["--session-dir", self.journals])
        if self.journal and not deny:
            flags.extend(["--resume", self.journal])
        env = {}
        if stall:
            (self.daemon / "token").write_text(stall.token)
            env["OMP_DAEMON_TCP"] = "127.0.0.1:" + str(stall.server_address[1])
        start = time.monotonic()
        proc = self.execute(binary, [*flags, "-p", prompt], **env)
        end = time.monotonic()
        report = (proc.stdout + proc.stderr).lower()
        files = list(self.journals.rglob("*.jsonl"))
        if stall:
            # The 10 s deadline starts before the worker connects to the daemon.
            check(stall.waits and end-start >= 10 and end-stall.waits[0] > 8, "lease stall was not exercised")
        if not deny:
            check("tool_execution_start" not in report and "tool_execution_end" not in report, "unexpected tool")
        if expect_loss:
            # The 19.6.1 CLI can stop before the first provider request.
            check(TIMEOUT in report and not files and len(provider.calls) <= 1, "wrong legacy failure")
            return
        check(proc.returncode == 0, f"OMP exited {proc.returncode}: {proc.stderr[:240]}")
        check(TIMEOUT not in report and "session persistence failed" not in report, "persistence warning")
        check(len(provider.calls) == (2 if deny else 1), "unexpected provider request count")
        for body in provider.calls:
            check(body["model"] == MODEL, "wrong model")
            check({t["function"]["name"] for t in body["tools"]} == {"bash", "workbench"}, "wrong tool menu")
        events = [json.loads(s) for s in proc.stdout.splitlines() if s.startswith("{")]
        if deny:
            ended = [e for e in events if e.get("type") == "tool_execution_end"]
            check(len(ended) == 1 and ended[0]["toolName"] == "bash" and ended[0]["isError"], "Bash denial")
            result = text(ended[0]["result"]).lower()
            check("requires approval" in result and "no interactive ui" in result, "wrong denial reason")
            check(any(m["role"] == "tool" and "requires approval" in text(m).lower()
                      for m in provider.calls[1]["messages"]), "missing refusal in provider history")
            check(not provider.marker.exists(), "unapproved Bash ran")
            return
        sent = [(m["role"], text(m)) for m in provider.calls[0]["messages"] if m["role"] in ("user", "assistant")]
        expected = [*self.history, ("user", prompt)]
        # OMP may prepend a reminder to the oldest user message.
        check(len(sent) == len(expected) and sent[0][0] == "user" and sent[0][1].endswith(expected[0][1])
              and sent[1:] == expected[1:], "provider history mismatch")
        answers = [text(e["message"]) for e in events
                   if e.get("type") == "message_end" and e["message"]["role"] == "assistant"]
        check(len(answers) == 1, "expected one assistant response")
        if reply == GUARDED:
            check(all(t in answers[0] for t in ("Workbench", "Bash", "No tool was called.")), "missing menu")
            check("No Bash approval" not in answers[0] and GUARDED not in answers[0], "approval claim leaked")
        else:
            check(answers == [reply], "ordinary text changed")
        self.history = [*expected, ("assistant", answers[0])]
        check(len(files) == 1 and self.journal in (None, files[0]), "journal missing, duplicated or moved")
        self.journal = files[0]
        rows = [json.loads(s) for s in self.journal.read_text().splitlines() if s.strip()]
        ids = [row["id"] for row in rows if row["type"] == "session"]
        check(len(ids) == 1 and ids[0] and self.session_id in (None, ids[0]), "changed session ID")
        self.session_id = ids[0]
        saved = [(m["role"], text(m)) for m in (r["message"] for r in rows if r["type"] == "message")]
        check(saved == self.history, "journal content mismatch")

    def plain(self, binary, **options):
        self.turn(binary, "Journal test " + uuid4().hex, "Response " + uuid4().hex, **options)


@contextmanager
def fixture():
    with tempfile.TemporaryDirectory(prefix="omp-session-") as tmp, serve(HTTPServer(("127.0.0.1", 0), Provider)) as server:
        yield Session(Path(tmp), server)


def run(current, previous, stall):
    with fixture() as session:
        version = session.version(current)
        print("Testing OMP", version, flush=True)
        if previous:
            check(session.version(previous) == "19.6.1" and version == "19.7.1",
                  "cross-version regression expects 19.6.1 followed by 19.7.1")
        session.turn(current, "What kinds of tools can you call on my phone? Reference " + uuid4().hex, GUARDED)
        session.turn(current, "What can you do on my phone?", ANSWER)
        session.turn(current, "Use Bash to run the harmless approval fixture.", "Done.", deny=True)
        print("PASS capability answers, four saved messages, resume and Bash refusal", flush=True)
    if previous:
        with fixture() as session:
            for binary in (previous, current, previous):
                session.plain(binary)
            print("PASS 19.6.1 to 19.7.1 and back, six messages in one journal", flush=True)
    if stall:
        for binary in ([previous, current] if previous else [current]):
            with fixture() as session, serve(ThreadingTCPServer(("127.0.0.1", 0), StalledLease)) as daemon:
                daemon.waits, daemon.token = [], uuid4().hex
                session.plain(binary, stall=daemon, expect_loss=binary == previous)
                if binary == previous:
                    print("PASS 19.6.1 reproduced lease timeout with no journal", flush=True)
                else:
                    session.plain(binary)
                    print("PASS stalled lease, offline save, reopen and append", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("current", type=Path, help="OMP executable with offline lease fallback")
    cli.add_argument("--previous", type=Path, help="also run the 19.6.1 / 19.7.1 regression")
    cli.add_argument("--stall", action="store_true", help="also simulate an unresponsive lease service")
    args = cli.parse_args()
    run(args.current.resolve(strict=True), args.previous.resolve(strict=True) if args.previous else None, args.stall)
