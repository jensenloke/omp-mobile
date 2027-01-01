"""Metadata-only inventory for a single confirmed folder. No file content access."""

from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from file_search import matches_query, root, safe_name

PAGE = 10
MAX_ENTRIES = 20_000
FOLDERS = ("DCIM/Camera", "Documents", "Download")
DAYS = {f"days-{n}": n for n in range(1, 32)}
TOP = {f"top-{n}": n for n in range(1, 101)}
PERIODS = {"today", "yesterday", "recent", "calendar", "all", *DAYS, *TOP}
MAX_VALUE = 2**53 - 1


class InventoryError(Exception):
    pass


def validate(req):
    if (
        type(req) is not dict
        or set(req) != {"op", "path", "order", "query", "limit", "offset", "review"}
        or any(type(v) is not str for v in req.values())
        or req["op"] != "photo_inventory"
        or req["path"] not in FOLDERS
        or req["order"] not in PERIODS
        or req["query"] not in ("list", "stats")
        or req["limit"] != str(PAGE)
    ):
        raise InventoryError("arguments")
    raw = req["offset"]
    if not 1 <= len(raw) <= 5 or not raw.isascii() or not raw.isdecimal():
        raise InventoryError("arguments")
    offset = int(raw)
    token = req["review"]
    if (
        str(offset) != raw
        or offset % PAGE
        or offset >= MAX_ENTRIES
        or (not offset and token != "start")
        or (
            offset
            and (
                req["query"] != "list"
                or len(token) != 64
                or not all(c in "0123456789abcdef" for c in token)
            )
        )
    ):
        raise InventoryError("arguments")
    return offset


def local_clock():
    # The Debian guest can have a different zone from Android.
    try:
        name = (
            subprocess.check_output(
                ["/data/data/com.termux/files/usr/bin/getprop", "persist.sys.timezone"],
                cwd="/",
                timeout=3,
                stderr=subprocess.DEVNULL,
            )
            .decode("ascii")
            .strip()
        )
        if not 1 <= len(name) <= 80:
            raise ValueError()
        zone = ZoneInfo(name)
        return datetime.now(zone)
    except (KeyError, ValueError, OSError, subprocess.SubprocessError):
        raise InventoryError("timezone") from None


def window(period, today):
    if period in TOP or period == "all":
        return None, None
    if period == "yesterday":
        return today - timedelta(days=1), today
    days = {"today": 1, "recent": 3, "calendar": today.weekday() + 1, **DAYS}[period]
    return today - timedelta(days=days - 1), today + timedelta(days=1)


def is_image(name):
    return matches_query(name, "@images") or name.casefold().endswith(".avif")


def records(fd, zone, lo, hi, accept=is_image):
    found = []
    with os.scandir(fd) as stream:
        for i, entry in enumerate(stream):
            if i >= MAX_ENTRIES:
                raise InventoryError("oversize")
            name = entry.name
            if name.startswith(".") or not accept(name):
                continue
            meta = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if not stat.S_ISREG(meta.st_mode):
                continue
            stamp = meta.st_mtime_ns // 1_000_000
            when = datetime.fromtimestamp(stamp / 1000, zone)
            if lo and not lo <= when.date() < hi:
                continue
            clean = safe_name(name).replace(chr(96), "?")
            if clean != name or len(name.encode("utf8")) > 255:
                # A redacted, unambiguous identifier for control characters.
                clean = (
                    clean[:112] + " [escaped " + hashlib.sha256(os.fsencode(name)).hexdigest()[:12] + "]"
                )
            found.append((stamp, clean, meta.st_size, when.date().isoformat()))
    found.sort(key=lambda x: (-x[0], x[1]))
    return found


def inventory(req, *, open_folder=root, clock=local_clock):
    return collect(req, validate(req), is_image, open_folder, clock)


def collect(req, offset, accept, open_folder, clock, mode=None):
    """Shared bounded snapshot. The caller has already validated req."""
    now = clock()
    day, zone = now.date(), now.tzinfo
    lo, hi = window(req["order"], day)
    fd = open_folder(req["path"])
    try:
        before = os.fstat(fd)
        found = records(fd, zone, lo, hi, accept)
        after = os.fstat(fd)
        if (before.st_mtime_ns, before.st_ctime_ns) != (after.st_mtime_ns, after.st_ctime_ns):
            raise InventoryError("changed")
    finally:
        os.close(fd)
    selected = found[: TOP.get(req["order"])]
    fingerprint = hashlib.sha256(
        json.dumps(
            [req["path"], req["query"], req["order"], str(zone), day.isoformat(), selected],
            ensure_ascii=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    if offset and (req["review"] != fingerprint or offset >= len(selected)):
        raise InventoryError("changed")
    total = sum(row[2] for row in selected)
    if total > MAX_VALUE:
        raise InventoryError("oversize")
    page = selected[offset : offset + PAGE] if (mode or req["query"]) == "list" else []
    return dict(
        op=req["op"],
        path=req["path"],
        query=req["query"],
        order=req["order"],
        offset=offset,
        zone=str(zone),
        day=day.isoformat(),
        count=len(selected),
        bytes=total,
        snapshot=fingerprint,
        items=[dict(modified=m, name=n, bytes=b, date=d) for m, n, b, d in page],
    )


def main():
    signal.alarm(14)
    try:
        request = json.loads(sys.stdin.buffer.read(1025))
        data = inventory(request)
    except InventoryError as exc:
        problem = str(exc)
    except FileNotFoundError:
        problem = "missing"
    except PermissionError:
        problem = "access"
    except (OSError, ValueError, TypeError, OverflowError):
        problem = "unavailable"
    else:
        print(json.dumps(data, separators=(",", ":")))
        return 0
    print(problem)
    return 1


if __name__ == "__main__":
    sys.exit(main())
