"""Exercise a real disposable OMP 35B terminal without opening model approval dialogs.

The synthetic commands below are keyboard/UI probes. They do not estimate
classifier accuracy. Only counters, timings and code hashes leave the fixture.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as r

ENTER, ESC, DOWN = b"\r", b"\x1b", b"\x1b[B"
BATT = ("battery and charging", ("% charged", "android battery health"))
DISK = ("free and used storage", ("shared storage", "free of"))
SCREEN = ("screenshots · sizes and dates", ("screenshots ·", "no images opened"))
CANCEL = ("Cancel", ("no phone check ran",))
SUGGEST = "suggested check"
UNCLEAR = "no clear match"
MANUAL = "choose a phone check"

# (case name, command argument, title, initially focused label, key sequence, final evidence)
def scenario(name, query, expected, *, title=SUGGEST, initial=None, keys=(ENTER,), proof=None):
    label, evidence = expected
    return name, query, title, initial or label, keys, proof or evidence


BASIC = [
    scenario("no_key", "Am I charging?", BATT, keys=(), proof=CANCEL[1]),
    scenario("escape", "Am I charging?", BATT, keys=(ESC,), proof=CANCEL[1]),
    scenario("decline", "Cancel my request", CANCEL, title=UNCLEAR),
    scenario("manual", "menu", BATT, title=MANUAL, initial="Cancel", keys=(DOWN, ENTER)),
    scenario("uncertain", "Is my phone charging?", BATT, title=UNCLEAR, initial="Cancel", keys=(DOWN, ENTER)),
    scenario("different_choice", "Am I charging?", CANCEL, initial=BATT[0], keys=(DOWN, ENTER)),
    scenario("charging", "Am I charging?", BATT),
    scenario("disk", "How much space do I have left?", DISK),
    scenario("ram", "Show me my RAM", ("available and total ram", ("ram ", " available of "))),
    scenario("storage_screens", "Check storage and screenshots",
             ("storage + screenshot sizes", DISK[1] + SCREEN[1])),
    scenario("power_storage", "Check the battery and my free space",
             ("battery and storage", BATT[1] + DISK[1])),
    scenario("model", "Which phone model is this?", ("phone model", ("phone model ·",))),
    scenario("android", "What Android version am I on?", ("android version", ("android version ·",))),
    scenario("sdk", "What is my Android API level?", ("android api level", ("android api level ·",))),
    scenario("chipset", "Phone chipset", ("chipset", ("chipset ·",))),
    scenario("screenshot_sizes", "Count the screenshots", SCREEN),
    scenario("apps", "How many apps are installed?", ("app count · saved snapshot", ("app snapshot ", "(not live)"))),
]
TIMING = [scenario("power_" + str(i+1), q, BATT) for i,q in enumerate((
    "Am I charging?", "How full is my battery?", "What is my battery percentage?",
    "Is my battery charging?", "Check the battery temperature", "Is my phone plugged in?",
    "What is the battery health?", "Show me the battery percentage",
    "How much charge is left?", "What's my battery percentage?"))]


def focus(out, expected):
    # Check an actual selection marker next to this exact option. A previous
    # answer, an editor echo or the word "Cancel" in the title cannot qualify.
    expected = expected.lower().encode()
    for marker in ("❯", "▸", "▶", "›", "→"):
        pos = out.rfind(marker.encode())
        if pos >= 0:
            row = out[pos:].split(b"\r",1)[0].split(b"\n",1)[0]
            if expected in row[:130]:
                return True
    return False


def wait(ui, folder, predicate, limit, why):
    deadline = time.monotonic() + limit
    while ui.status is None and time.monotonic() < deadline:
        data = ui.pump(.001)
        r.check(r.events(folder) == ["ready"], "provider or agent activity in a local command")
        if predicate(data):
            return time.monotonic()
    # Do not log UI contents, device data, prompts or tool results.
    data = ui.data.lower()
    known = [name for name in (SUGGEST, MANUAL, UNCLEAR, "mobile data unavailable", "idle omp",
             "unavailable. no verified result", "cancelled.", "no phone check ran",
             "android battery health", "shared storage") if name.encode() in data]
    raise r.Failure(why + " (" + ", ".join(known) + ")")


def key(ui, value):
    r.check(ui.status is None, "terminal exited")
    ui.data.clear()
    r.check(os.write(ui.fd, value) == len(value), "short key input")
    return time.monotonic()


def exercise(ui, folder, cases, stats=None):
    r.check(b"/phone menu" in ui.data.lower(), "help does not advertise the new menu")
    r.check(r.events(folder) == ["ready"], "unexpected startup events")
    def mtime():
        return stats.stat().st_mtime_ns if stats and stats.exists() else 0
    baseline, old = mtime(), r.journal(folder)[1:]
    records = []
    for name, query, title, initial, keys, proofs in cases:
        ui.send("/phone " + query)
        start = time.monotonic()
        def offered(data):
            anchor = data.rfind(title.encode())
            return anchor >= 0 and focus(data[anchor:], initial)
        ready = wait(ui, folder, offered, 12, name + " missing expected initial selection")
        # Let any pending UI output finish. Never press Enter on an unknown dialog.
        ui.pump(.15)
        r.check(r.events(folder) == ["ready"] and mtime() == baseline, "unexpected model activity")
        r.check(r.journal(folder)[1:] == old, "command changed the conversation before confirmation")
        if not keys:
            # Leave a highlighted read strictly unattended. No Enter or Escape.
            ui.data.clear()
            stopped = wait(ui, folder, lambda out: b"no phone check ran" in out or b"% charged" in out,
                           53, "unattended picker failed to close")
            ui.pump(.3)
            r.check(42 <= stopped-ready <= 53 and b"no phone check ran" in ui.data.lower()
                    and b"% charged" not in ui.data.lower(), "unattended picker accepted a read")
            r.check(r.events(folder) == ["ready"] and mtime() == baseline and r.journal(folder)[1:] == old,
                    "provider or chat activity on expiry")
            record = dict(case=name, menu_ms=round((ready-start)*1000), result_ms=None,
                          expired_ms=round((stopped-ready)*1000), cancelled=True)
            records.append(record)
            print(json.dumps(record),flush=True)
            continue
        if keys[0] == DOWN:
            target = "Cancel" if name == "different_choice" else BATT[0]
            key(ui, DOWN)
            wait(ui, folder, lambda out: focus(out, target), 3, name + " wrong override")
            ui.pump(.12)
        r.check(r.events(folder) == ["ready"], "tool or provider before key")
        confirmed = key(ui, keys[-1])
        visible = wait(ui, folder, lambda out: all(t.encode() in out for t in proofs),
                       35, name + " missing expected result")
        ui.pump(.24)
        r.check(r.events(folder) == ["ready"] and mtime() == baseline, "unexpected model activity")
        r.check(r.journal(folder)[1:] == old, "command created a chat or task entry")
        record = dict(case=name, menu_ms=round((ready-start)*1000),
                      result_ms=round((visible-confirmed)*1000), cancelled=proofs==CANCEL[1])
        records.append(record)
        print(json.dumps(record), flush=True)
    ui.send("/exit")
    ui.pump(25)
    r.check(ui.status == 0, "unclean exit")
    r.check(r.events(folder) == ["ready"] and mtime() == baseline, "unexpected provider or session activity")
    r.check(r.journal(folder)[1:] == old, "unexpected journal change on close")
    return records


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plugin-dir", type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--timing", action="store_true")
    mode.add_argument("--battery-panel", type=Path, help="Pinned prior synthetic battery TSV")
    p.add_argument("--report", type=Path, required=True)
    args = p.parse_args()
    os.umask(0o077)
    r.check(not args.report.exists(), "report already exists")
    guest = Path(os.environ["PREFIX"])/"var/lib/proot-distro/containers/debian/rootfs"
    root = guest/r.HOME.relative_to("/")
    base = r.HOME/".local/share/omp-replays"
    adapter = Path.home()/".local/share/local-ai-mobile"
    plugin = args.plugin_dir or r.installed_plugin(root)
    folder = guest/plugin.relative_to("/")
    files = ("src/index.js","src/phone-checks.js","src/suggest.mjs","src/check-encoder.mjs","src/suggest-weights.json")
    def digests():
        return {name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in files}
    before = digests()
    with (Path.home()/".omp-prefix-benchmark.lock").open("r") as lock:
        fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
        r.safe(adapter)
        with tempfile.TemporaryDirectory(dir=guest/base.relative_to("/"),prefix="checks-") as td, socket.socket() as deny:
            d = Path(td)
            loc = base/d.name
            for sub in ("agent","work","tmp","daemon"):
                (d/sub).mkdir(mode=0o700)
            (d/"agent/models.yml").symlink_to("/home/jensen/.omp/agent/models.yml")
            (d/"guard.js").write_text(r.GUARD)
            deny.bind(("127.0.0.1",0))
            launcher = r.launcher_for(args.plugin_dir,d,loc,guest)
            ui = r.Terminal(r.command(loc, launcher, None, [], "http://127.0.0.1:"+str(deny.getsockname()[1])))
            try:
                r.wait_start(ui,d,0)
                if args.battery_panel:
                    import field_menu
                    results = field_menu.exercise(ui, d, args.battery_panel, adapter/"last-stats.json",
                                                  lambda: r.safe(adapter))
                else:
                    results = exercise(ui, d, TIMING if args.timing else BASIC, adapter/"last-stats.json")
            finally:
                ui.close()
    r.check(before==digests(), "plugin files changed")
    report = dict(candidate=bool(args.plugin_dir),timing=args.timing,plugin=plugin.name,
                  files=before,results=results,clean_exit=True,provider_events=0,adapter_stats_updates=0,
                  tool_events=0,journal_changes=0)
    if args.battery_panel:
        report["panel_sha"]=field_menu.PANEL_SHA
    with args.report.open("x") as f:
        json.dump(report,f,indent=2)
    print("Verified",len(results),"keyboard checks with no chat provider, model tools or chat entries.",flush=True)


if __name__=="__main__":
    main()
