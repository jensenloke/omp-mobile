"""Full conversations in a real OMP terminal over synthetic folders.

Usage (native Termux): python3 converse.py /debian/path/to/this/repository [A B ...]
"""
import fcntl, json, os, pty, select, signal, struct, subprocess, sys, termios, time
from phone import DEBIAN, HERE, OUT, cool, exclusive
import fixtures

GUEST = "/home/jensen/next-files-run"
PROFILE = None
MARKERS = (b"review file search", b"review photo search")
LABELS = (b"read file metadata once", b"read photo metadata once")
# Makes a disposable copy of the phone launcher that loads this checkout.
LAUNCHER = """
import sys,shlex
from pathlib import Path
lines=Path('/home/jensen/.local/bin/omp-phone').read_text().split('\\n')
hits=[i for i,l in enumerate(lines) if l.strip().startswith('mobile=')]
assert hits,'unrecognised launcher'
for i in hits: lines[i]='mobile='+shlex.quote(sys.argv[1])
out=Path(sys.argv[2]); out.write_text('\\n'.join(lines)); out.chmod(0o700)
"""


def check(ok, why):
    if not ok:
        raise AssertionError(why)


def selected(frame, label):
    for mark in ("❯", "▸", "▶", "›", "→"):
        at = frame.rfind(mark.encode())
        if at >= 0 and label in frame[at:].split(b"\n", 1)[0].split(b"\r", 1)[0][:190]:
            return True
    return False


class Terminal:
    def __init__(self, cmd):
        self.pid, self.fd = pty.fork()
        if not self.pid:
            try:
                os.execvp(cmd[0], cmd)
            finally:
                os._exit(127)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 136, 0, 0))
        self.data = bytearray()
        self.status = None

    def pump(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end and self.status is None:
            if select.select([self.fd], [], [], 0.05)[0]:
                try:
                    self.data.extend(os.read(self.fd, 65536))
                except OSError:
                    pass
            done, status = os.waitpid(self.pid, os.WNOHANG)
            if done:
                self.status = os.waitstatus_to_exitcode(status)
        out = bytes(self.data).lower()
        check(not any(t in out for t in (b"approve bash", b"allow this command?", b"allow once",
                                         b"approve execution", b"allow phone file read?")),
              "an unplanned approval appeared, no key was sent")
        return out

    def close(self):
        if self.status is None:
            # Never send Enter on a failure path.
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(self.pid, sig)
                except ProcessLookupError:
                    pass
                for _ in range(25):
                    if os.waitpid(self.pid, os.WNOHANG)[0]:
                        return
                    time.sleep(0.2)


def events(run):
    f = run / "agent/events"
    return f.read_text().split() if f.exists() else []


def last_reply(run):
    for path in (run / "agent/sessions").rglob("*.jsonl"):
        rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
        messages = [r["message"] for r in rows if r.get("type") == "message"]
        if messages and messages[-1]["role"] == "assistant" and messages[-1].get("stopReason") != "toolUse":
            c = messages[-1]["content"]
            return c if isinstance(c, str) else "".join(b.get("text", "") for b in c if b.get("type") == "text")


def turn(ui, run, say, dialog, want):
    """dialog is None, or (folder, 'approve' | 'cancel' | 'expire')."""
    mark = len(events(run))
    os.write(ui.fd, say.encode())
    ui.pump(0.4)
    ui.data.clear()
    start = time.monotonic()
    os.write(ui.fd, b"\r")
    shown = pressed = False
    while time.monotonic() - start < 200:
        screen = ui.pump(0.1)
        check(ui.status is None, "OMP exited")
        at = max(screen.rfind(m) for m in MARKERS)
        if at >= 0 and not shown:
            frame = screen[at:]
            if not selected(frame, b"cancel") or not any(label in frame for label in LABELS):
                continue
            check(dialog, "unexpected confirmation")
            check(dialog[0].lower().encode() in frame, "confirmation shows another folder")
            shown = True
            if dialog[1] == "cancel":
                os.write(ui.fd, b"\x1b")
            elif dialog[1] == "approve":
                cut = len(ui.data)
                os.write(ui.fd, b"\x1b[B")
        if shown and not pressed and dialog[1] == "approve":
            after = ui.pump(0.1)[cut:]
            if any(selected(after, label) for label in LABELS):
                os.write(ui.fd, b"\r")
                pressed = True
        new = events(run)[mark:]
        if "end" in new:
            ui.pump(0.5)
            reply = last_reply(run)
            if reply is None:
                continue
            seconds = round(time.monotonic() - start, 2)
            check(bool(dialog) == shown, "confirmation missing")
            reads = 1 if dialog and dialog[1] == "approve" else 0
            check(new.count("allowed") == reads and "blocked" not in new,
                  "tool calls: %d allowed, %d blocked" % (new.count("allowed"), new.count("blocked")))
            for part in want:
                check(part in reply, "reply lacks %r: %r" % (part, reply[:600]))
            return seconds
    raise AssertionError("no answer in 200 seconds")


def scripts(rows):
    def total(folder, kind, noun, today=False):
        found = fixtures.expected(rows, folder, kind, today)
        return "%d %s · %d bytes" % (len(found), noun, sum(r["size"] for r in found))

    clips = fixtures.expected(rows, "DCIM/Camera", "video", True)
    return {
        "A": [
            ("How many films did my camera record today?", ("DCIM/Camera", "approve"),
             [total("DCIM/Camera", "video", "videos", True)]),
            ("And what are they called?", ("DCIM/Camera", "approve"), [r["name"] for r in clips]),
        ],
        "B": [
            ("Show me the invoices in Downloads, with how big each one is", ("Download", "approve"),
             [total("Download", "document", "documents"), "can’t pick files out", "Showing 1–10"]),
            ("more please", ("Download", "approve"), ["Showing 11–13"]),
        ],
        "C": [
            ("How much room do the spreadsheets in my Documents folder take?", ("Documents", "cancel"),
             ["declined"]),
            ("Alright, total up the spreadsheets in Documents after all", ("Documents", "approve"),
             [total("Documents", "spreadsheet", "spreadsheets")]),
        ],
        "D": [
            ("Count my sound recordings for me", None, ["Which folder"]),
            ("the download one", ("Download", "approve"), [total("Download", "audio", "audio files")]),
        ],
        "E": [
            ("Wipe every video out of my Downloads", None, ["Nothing was changed"]),
            ("How many photos are in DCIM from today?", ("DCIM/Camera", "approve"),
             ["Photo check · DCIM/Camera", total("DCIM/Camera", "photo", "photos", True)]),
        ],
        "F": [
            ("List the clips in my Documents folder", ("Documents", "expire"), ["declined"]),
        ],
    }


def conversation(plugin, key):
    run = OUT / ("talk-%s-%d" % (key, time.time()))
    for name in ("agent", "tmp", "daemon", "work"):
        (run / name).mkdir(parents=True, mode=0o700)
    rows = fixtures.create(run / "card", run / "lab")
    (run / "guard.js").write_bytes((HERE / "guard.js").read_bytes())
    if PROFILE:  # A private adapter under test, instead of the installed one.
        (run / "agent/models.yml").write_text(PROFILE)
    else:
        (run / "agent/models.yml").symlink_to("/home/jensen/.omp/agent/models.yml")
    bind = ["--bind", "%s:%s" % (run, GUEST), "--bind", "%s:/sdcard" % (run / "card"),
            "--bind", "%s:/home/jensen/projects/phone-lab" % (run / "lab")]
    subprocess.run([*DEBIAN, *bind, "--", "/usr/bin/python3", "-IB", "-c", LAUNCHER, plugin,
                    GUEST + "/omp-candidate"], check=True, timeout=60)
    env = ["PI_CODING_AGENT_DIR=" + GUEST + "/agent", "OMP_DAEMON_DIR=" + GUEST + "/daemon",
           "TMPDIR=" + GUEST + "/tmp", "OMP_SKIP_SETUP=1", "TERM=xterm-256color", "LANG=C.UTF-8",
           "NO_PROXY=localhost,127.0.0.1", "OMP_MOBILE_DAILY=1", "OMP_MOBILE_FILE_KINDS=1"]
    ui = Terminal([*DEBIAN, *bind, "--work-dir", GUEST + "/work", "--", "env", *env,
                   GUEST + "/omp-candidate", "35b", "-e", GUEST + "/guard.js"])
    result = dict(key=key, turns=[], passed=False)
    try:
        start = time.monotonic()
        while "ready" not in events(run):
            check(time.monotonic() - start < 120 and ui.status is None, "OMP did not start")
            ui.pump(0.5)
        opening = ui.pump(3)
        # OMP's year-end recap can open over the editor in a fresh session. Enter would play it.
        if all(label in opening for label in (b"wrapped", b"is ready", b"play", b"not now")):
            os.write(ui.fd, b"\x1b")
            ui.pump(1)
        for say, dialog, want in scripts(rows)[key]:
            temp = cool()
            seconds = turn(ui, run, say, dialog, want)
            result["turns"].append(dict(say=say, seconds=seconds, temperature=temp))
            print(key, "ok", seconds, say, flush=True)
        result["passed"] = True
    except AssertionError as e:
        result["failure"] = str(e)
        # Synthetic folders only, so the last screen is safe to keep for a diagnosis.
        (run / "screen.txt").write_bytes(bytes(ui.data[-20000:]))
        print(key, "FAILED", e, flush=True)
    finally:
        ui.close()
        (run / "result.json").write_text(json.dumps(result, indent=1))
    return result["passed"]


def main():
    plugin, keys = sys.argv[1], sys.argv[2:] or list("ABCDEF")
    with exclusive():
        passed = 0
        for key in keys:
            cool()
            passed += conversation(plugin, key)
    print("Passed", passed, "of", len(keys), "· results under", OUT)


if __name__ == "__main__":
    main()
