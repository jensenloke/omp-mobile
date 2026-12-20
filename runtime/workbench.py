"""Private OMP tool transport. Only fixed read operations and bounded phone-lab files."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workspace import Workspace, WorkspaceError
from inventory import apps
from file_search import find, extract

BIN = "/data/data/com.termux/files/usr/bin/"
READS = {
    "termux-battery-status": [BIN + "termux-battery-status"],
    "df -h /sdcard": ["/usr/bin/df", "-h", "/sdcard"],
    "free -h": ["/usr/bin/free", "-h"],
    "gh --version": ["/usr/bin/gh", "--version"],
    "git --version": ["/usr/bin/git", "--version"],
    "python3 --version": ["/usr/bin/python3", "-I", "--version"],
    **{
        "getprop " + prop: [BIN + "getprop", prop]
        for prop in (
            "ro.product.model",
            "ro.product.manufacturer",
            "ro.build.version.release",
            "ro.build.version.sdk",
            "ro.soc.model",
        )
    },
}


PHOTOS = re.compile(r"ls -t /sdcard/DCIM/Camera/? ?\| ?head -(?:n )?([1-9]|10)")
PDFS = re.compile(
    r"find /sdcard/Download/? -maxdepth 1 (?:-type f )?-(?:i?name) ['\"]\*\.pdf['\"] ?\| ?wc -l"
)


def latest_photos(folder, limit, *, largest=False):
    """Top camera files by modification time or byte size, with a stable tie break."""
    import heapq
    import stat
    if not 1 <= limit <= 10:
        raise ValueError("Expected 1 to 10 photos")

    def candidates(entries):
        for entry in entries:
            if entry.name.startswith(".") or Path(entry.name).suffix.lower() not in (
                ".jpg", ".jpeg", ".heic", ".heif", ".png", ".webp", ".dng", ".avif"
            ):
                continue
            try:
                info = entry.stat(follow_symlinks=False)
            except FileNotFoundError:
                continue
            if stat.S_ISREG(info.st_mode):
                yield info.st_size if largest else info.st_mtime_ns, entry.name, info.st_size

    fd = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        with os.scandir(fd) as entries:
            rows = heapq.nlargest(limit, candidates(entries))
    finally:
        os.close(fd)
    return [{"name": name, "bytes": size} for _, name, size in rows]


def fixed_read(command):
    return isinstance(command, str) and bool(
        command in READS or PHOTOS.fullmatch(command) or PDFS.fullmatch(command)
    )


def read_command(command, *, timeout=10):
    if not isinstance(command, str):
        raise ValueError("Expected a command string")
    if command in READS:
        # No shell and no PATH resolution of user-supplied commands.
        return subprocess.check_output(
            READS[command],
            cwd="/",
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
        ).strip()
    photos = PHOTOS.fullmatch(command)
    if photos:
        # Return sizes on the first tool call. Never read image data.
        return json.dumps(latest_photos("/sdcard/DCIM/Camera", int(photos[1])))
    if PDFS.fullmatch(command):
        with os.scandir("/sdcard/Download") as entries:
            return str(
                sum(
                    p.is_file(follow_symlinks=False)
                    and (p.name.lower() if "-iname" in command else p.name).endswith(".pdf")
                    for p in entries
                )
            )
    raise ValueError("Not a fixed read. Other commands require normal Bash approval.")


def device_stats():
    """Collect independent, allowlisted reads within the extension's 21s limit."""
    deadline = time.monotonic() + 14
    result = {}
    for command in ("getprop ro.product.model", "getprop ro.soc.model",
                    "getprop ro.build.version.release", "free -h", "df -h /sdcard",
                    "termux-battery-status"):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            output = read_command(command, timeout=min(6 if command == "termux-battery-status" else 2, remaining))
            if output and len(output) <= 1024:
                result[command] = output
        except (OSError, UnicodeError, subprocess.SubprocessError):
            continue
    return json.dumps(result)


def dispatch(req):
    if not isinstance(req, dict):
        raise ValueError("Expected an object")
    if req.get("op") in ("find", "extract"):
        return json.dumps(find(req) if req["op"] == "find" else extract(req))
    if req == {"op": "list", "path": "/sdcard/DCIM/Camera", "query": "largest"}:
        return json.dumps(latest_photos("/sdcard/DCIM/Camera", 10, largest=True))
    if req == {"op": "device_stats"}:
        return device_stats()
    if req.get("op") == "device_stats":
        raise ValueError("Device stats takes no arguments")
    if set(req) == {"command"}:
        return read_command(req["command"])
    if req.get("op") == "apps":
        q = req.get("query", "")
        if not isinstance(q, str) or not re.fullmatch(r"[a-zA-Z0-9_. -]{2,60}", q) or not q.strip():
            raise ValueError("Specify an app name or package")
        return apps(count=True) if q == "--count" else apps(name=q)
    ws = Workspace.for_phone()
    try:
        if req.get("op") == "test":
            path = req.get("path")
            if not isinstance(path, str) or not re.fullmatch(
                r"(?:[A-Za-z0-9_-]+/)*test_[A-Za-z0-9_]+\.py", path
            ):
                raise ValueError("Use a relative test_name.py file in phone-lab")
            parent = Path(path).parent
            items = ws.run(dict(op="list", path=str(parent)))["entries"]
            names = [e["name"] for e in items if e["type"] == "file" and e["name"].endswith(".py")]
            if not 1 <= len(names) <= 20 or Path(path).name not in names:
                raise ValueError("Expected a small suite of Python modules including the test")
            files = {name: ws.run(dict(op="read", path=str(parent / name)))["content"] for name in names}
            completed = subprocess.run(
                ["/usr/bin/python3", "-IB", str(HERE / "isolated_tests.py")],
                cwd="/",
                input=json.dumps({"files": files, "test": Path(path).name}),
                capture_output=True,
                text=True,
                timeout=16,
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
            if not completed.stdout:
                raise ValueError("No test report. Isolated execution unavailable.")
            report = json.loads(completed.stdout)
            report["ok"] = completed.returncode == 0 and report.get("ok") is True
            output = report.get("output", "")
            if len(output) > 3600:
                report["output"] = output[:900] + "\n... clipped ...\n" + output[-2600:]
                report["display_clipped"] = True
            return json.dumps(report)
        result = ws.run(req)
        if req.get("op") == "read":
            raw = req.get("offset", "0")
            if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{1,6}", raw):
                raise ValueError("Read offset must be a decimal character index")
            offset = int(raw)
            text = result["content"]
            if offset > len(text):
                raise ValueError("Offset after end of file")
            end = min(len(text), offset + 4000)
            while len(json.dumps(text[offset:end])) > 14500:
                end = offset + (end - offset) // 2
            result["content"] = text[offset:end]
            if offset or end < len(text):
                result.update(partial=True, offset=str(offset), characters=len(text))
                if end < len(text):
                    result["next_offset"] = str(end)
        if len(json.dumps(result)) > 16000:
            raise ValueError("Too long to display. Use approved Bash to inspect a smaller range.")
        return json.dumps(result)
    finally:
        ws.close()


if __name__ == "__main__":
    try:
        data = sys.stdin.buffer.read(65537)
        if len(data) > 65536:
            raise ValueError("Request too large")
        print(dispatch(json.loads(data)))
    except (OSError, ValueError, KeyError, TypeError, WorkspaceError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)[:400]}))
        sys.exit(1)
