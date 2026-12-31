"""Cross-check the actual reader with a calendar oracle over disposable files."""
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import sys
import tempfile
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from photo_inventory import FOLDERS, PERIODS, inventory


def examples(directory):
    now = datetime(2027, 1, 1, 0, 1, tzinfo=ZoneInfo("Asia/Singapore"))
    files = []
    # Tie timestamps and cross both local midnight and the end of the year.
    for i in range(103):
        label = ("Café ", "🎆 ", "假日 ")[i % 3] + str(i).zfill(3) + ".JPG"
        file = directory / label
        file.write_bytes(bytes(i + 1))
        modified = now - timedelta(hours=18 * (i // 2))
        stamp = int(modified.timestamp())
        os.utime(file, (stamp, stamp))
        files.append((stamp, file.name, i + 1, (now.date() - modified.date()).days))
    files.sort(key=lambda f: (-f[0], f[1]))
    for name in [".private.jpg", "ignore.txt"]:
        (directory / name).touch()
    (directory / "other.jpg").mkdir()
    (directory / "link.jpg").symlink_to(files[0][1])

    def open_fixture(folder):
        assert folder == path
        return os.open(directory, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)

    def expected(period):
        if period.startswith("top-"):
            return files[:int(period[4:])]
        if period.startswith("days-"):
            return [f for f in files if f[3] < int(period[5:])]
        span = {"recent": {0, 1, 2}, "yesterday": {1}, "today": {0},
                "calendar": {0, 1, 2, 3, 4}, "all": set(range(104))}
        return [f for f in files if f[3] in span[period]]

    for path in FOLDERS:
        for order in sorted(PERIODS):
            wanted = expected(order)
            for query in ("list", "stats"):
                req = dict(op="photo_inventory", path=path, query=query, order=order,
                           limit="10", offset="0", review="start")
                # Read every page of the two largest lists. The other cases
                # exercise the reader and the totals at the first page.
                end = len(wanted) if query == "list" and order in ("all", "top-100") else 1
                for start in range(0, end, 10):
                    req["offset"] = str(start)
                    receipt = inventory(req, open_folder=open_fixture, clock=lambda: now)
                    names = [f[1] for f in wanted[start:start+10]] if query == "list" else []
                    assert receipt["count"] == len(wanted)
                    assert receipt["bytes"] == sum(f[2] for f in wanted)
                    assert [item["name"] for item in receipt["items"]] == names
                    print(json.dumps([req, receipt, int(now.timestamp())*1000]))
                    req["review"] = receipt["snapshot"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as name:
        examples(Path(name))
