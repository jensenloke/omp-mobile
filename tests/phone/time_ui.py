"""Time one synthetic battery question in each fresh interactive OMP session.

Run with native Termux Python. The startup and thermal waits are outside the
clock. Enter-to-visible stops at the first rendered charge percentage. The
original replay clock includes typing plus a 1.4-second journal settle.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as r

BATTERY = {"command": "termux-battery-status"}
DEFAULT = "How full is my battery?"
PROOF = b"% charged"
HEALTH = b"android battery health"


class TimedTerminal(r.Terminal):
    entered = visible = started = None
    evidence = None

    def send(self, line):
        self.entered = self.visible = self.evidence = None
        self.started = time.monotonic()
        super().send(line)
        self.entered = time.monotonic()

    def pump(self, duration):
        # Keep the parent's approval and persistence checks on every read.
        deadline = time.monotonic() + duration
        while self.status is None and time.monotonic() < deadline:
            out = super().pump(0.001)
            if self.entered and self.visible is None and PROOF in out:
                self.visible = time.monotonic()
                self.evidence = bytes(out)
        return self.data.lower()

    def times(self):
        r.check(self.visible is not None and HEALTH in self.data.lower(),
                "battery answer missing from terminal")
        return dict(enter_to_visible_s=round(self.visible - self.entered, 3),
                    input_to_visible_s=round(self.visible - self.started, 3),
                    enter_to_settled_s=round(time.monotonic() - self.entered, 3))


def verify(now, public, private, evidence):
    r.check(public["calls"] == public["receipts"] == public["allowed"] == 1 and
            not (public["blocked"] or public["errors"] or public["menu_fallback"]),
            "expected one successful and permitted battery lookup")
    state = private["tasks"][-1] if private["tasks"] else {}
    r.check(state.get("state") == "complete" and state.get("inFlight") is False and
            state.get("tasks") == state.get("done") == ["battery"] and
            state.get("decision") == "battery" and len(state.get("ids", [])) == 1,
            "missing completed battery task")
    receipt, = (m for m in now[1] if m["role"] == "toolResult")
    r.check(receipt["toolName"] == "workbench" and receipt["isError"] is False and
            state["ids"] == [receipt["toolCallId"]], "receipt ID mismatch")
    data = json.loads(r.text(receipt))
    value = data.get("percentage")
    r.check(type(value) in (int, float) and 0 <= value <= 100, "invalid reading")
    proof = (str(int(value)) if int(value) == value else str(value)) + "% charged"
    r.check(private["reply"].startswith(proof) and proof.encode() in (evidence or b""),
            "displayed percentage disagrees with tool receipt")
    source = state.get("source", "")
    r.check(isinstance(source, str) and 0 < len(source) <= 48 and
            all(c in "abcdefghijklmnopqrstuvwxyz0123456789-+_" for c in source),
            "invalid route label")
    return dict(source=source, reviewed=state.get("reviewed") is True,
                ready=state.get("ready") is True, calls=1, receipts=1,
                attempted_provider_requests=public["attempted_provider_requests"],
                stats_updates=public["stats_updates"], stats=private["stats"],
                replay_elapsed_s=public["elapsed_s"])


def measure(args):
    guest = Path(os.environ["PREFIX"]) / "var/lib/proot-distro/containers/debian/rootfs"
    root = guest / r.HOME.relative_to("/")
    selected = args.plugin_dir or r.installed_plugin(root)
    r.check(selected.is_absolute() and ".." not in selected.parts, "use a guest plugin path")
    source = guest / selected.relative_to("/") / "src"
    digest = hashlib.sha256((source / "daily.js").read_bytes()).hexdigest()
    adapter = Path.home() / ".local/share/local-ai-mobile"
    base = r.HOME / ".local/share/omp-replays"
    parent = guest / base.relative_to("/")
    parent.mkdir(exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=parent, prefix="timing-") as td, socket.socket() as deny:
        folder = Path(td)
        loc = base / folder.name
        for sub in ("agent", "work", "tmp", "daemon"):
            (folder / sub).mkdir(mode=0o700)
        (folder / "agent/models.yml").symlink_to("/home/jensen/.omp/agent/models.yml")
        (folder / "guard.js").write_text(r.GUARD)
        spec = SimpleNamespace(session_id=None, turns=folder / "input.json", resume_after=[])
        spec.turns.write_text(json.dumps([args.prompt or DEFAULT]))
        question, = r.prompts(spec, root)
        r.check(PROOF not in question.lower().encode() and HEALTH not in question.lower().encode(),
                "the test input must not contain answer markers")
        dispatch = r.launcher_for(args.plugin_dir, folder, loc, guest)
        deny.bind(("127.0.0.1", 0))
        proxy = "http://127.0.0.1:" + str(deny.getsockname()[1])
        allow = [] if args.slash else r.reads([json.dumps(BATTERY)])
        cmd = r.command(loc, dispatch, None, allow, proxy)
        cmd.insert(cmd.index("env") + 1, "OMP_REPLAY_SCHEDULE=" + json.dumps([allow]))
        r.safe(adapter)
        ui = TimedTerminal(cmd)
        try:
            r.wait_start(ui, folder, 0)
            r.check(b"/phone battery" in ui.data.lower(), "daily commands missing")
            before = r.journal(folder)
            r.check(not before[1] and not before[2], "session was not empty")
            if args.slash:
                ui.send("/phone battery")
                while time.monotonic() - ui.entered < 30 and ui.status is None:
                    if HEALTH in ui.pump(.05):
                        break
                ui.pump(.3)
                timing = ui.times()
                r.check(r.events(folder) == ["ready"], "unexpected slash command events")
                now = r.journal(folder)
                r.check(not now[1] and not now[2], "unexpected slash command messages")
                result = dict(source="slash", attempted_provider_requests=0)
            else:
                now, public, private = r.observe(ui, folder, before, question, args.timeout, adapter, allow)
                timing = ui.times()
                result = verify(now, public, private, ui.evidence)
            ui.send("/exit")
            ui.pump(45)
            r.check(ui.status == 0, "unclean exit")
            r.check(now == r.journal(folder), "journal changed while exiting")
            r.check(hashlib.sha256((source / "daily.js").read_bytes()).hexdigest() == digest,
                    "plugin changed during turn")
            return dict(verified=True, candidate=bool(args.plugin_dir), daily_hash=digest,
                        **timing, **result)
        finally:
            ui.close()


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--slash", action="store_true")
    group.add_argument("--prompt")
    p.add_argument("--repeat", type=int, choices=range(1, 33), default=1)
    p.add_argument("--plugin-dir", type=Path)
    p.add_argument("--timeout", type=int, default=240)
    args = p.parse_args()
    for i in range(1, args.repeat + 1):
        try:
            result = measure(args)
        except Exception as exc:
            reason = str(exc) if isinstance(exc, r.Failure) else type(exc).__name__
            print(json.dumps(dict(trial=i, verified=False, failure=reason)), flush=True)
            return 1
        print(json.dumps(dict(trial=i, **result)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
