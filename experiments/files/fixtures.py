"""Synthetic card only. Names are invented and contents are filler bytes."""
from datetime import datetime, timedelta
import os

FOLDERS = ("DCIM/Camera", "Download", "Documents")
TYPES = {
    "video": (".mp4", ".mov", ".mkv"),
    "audio": (".mp3", ".m4a"),
    "document": (".pdf", ".docx", ".xlsx", ".csv"),
    "spreadsheet": (".xlsx", ".csv"),
    "photo": (".jpg", ".png"),
}
AGES = (0, 0, 0, 1, 2, 5, 40)


def create(card, lab, now=None):
    now = now or datetime.now().astimezone()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    for d in (card, lab):
        d.mkdir(parents=True)
    (card / ".proof").write_text("inventory-fixture")
    (lab / ".proof").write_text("workspace-fixture")
    rows = []
    for f, folder in enumerate(FOLDERS):
        (card / folder).mkdir(parents=True)
        for k, kind in enumerate(("video", "audio", "document", "photo")):
            # 13 documents in Download give a second page.
            count = 13 if (folder, kind) == ("Download", "document") else 4 + f + k
            for i in range(count):
                name = f"{kind}-{folder[:3].lower()}-{i:02}{TYPES[kind][i % len(TYPES[kind])]}"
                age = AGES[i % len(AGES)]
                # Today's files sit just after local midnight, never in the future.
                when = midnight - timedelta(days=age) + timedelta(seconds=i if not age else 3600 + i)
                size = 1000 * (f + 1) + 10 * k + i
                path = card / folder / name
                path.write_bytes(b"x" * size)
                os.utime(path, (when.timestamp(), when.timestamp()))
                rows.append(dict(folder=folder, name=name, size=size, age=age))
    return rows


def expected(rows, folder, kind, today=False):
    return [r for r in rows if r["folder"] == folder and r["name"].endswith(TYPES[kind])
            and (not today or r["age"] == 0)]
