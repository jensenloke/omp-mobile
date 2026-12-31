"""Only disposable, synthetic directories. No Android or image library required."""

import json, os, sys, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
import photo_inventory as photo


class Inventory(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)
        self.day = datetime(2026, 12, 31, tzinfo=ZoneInfo("Asia/Singapore"))
        self.request = dict(
            op="photo_inventory",
            query="list",
            path="DCIM/Camera",
            order="recent",
            limit="10",
            offset="0",
            review="start",
        )
        self.calls = 0

    def setup_file(self, name, seconds=0, size=123):
        f = self.folder / name
        f.write_bytes(b"x" * size)
        t = self.day.timestamp() + seconds
        os.utime(f, (t, t))
        return f

    def root(self, path):
        self.calls += 1
        return os.open(self.folder, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)

    def scan(self, **kw):
        return photo.inventory(
            {**self.request, **kw}, open_folder=self.root, clock=lambda: self.day + timedelta(hours=13)
        )

    def test_calendar_and_boundaries(self):
        for i, delta in enumerate([-172801, -172800, -86400, -1, 0, 86400]):
            self.setup_file(f"x{i}.jpeg", delta, i + 1)
        for period, indices in [
            ("recent", [4, 3, 2, 1]),
            ("today", [4]),
            ("yesterday", [3, 2]),
            ("days-2", [4, 3, 2]),
            ("calendar", [4, 3, 2, 1, 0]),
            ("top-2", [5, 4]),
            ("all", [5, 4, 3, 2, 1, 0]),
        ]:
            with self.subTest(period=period):
                report = self.scan(order=period)
                self.assertEqual([x["name"] for x in report["items"]], [f"x{i}.jpeg" for i in indices])
                self.assertEqual(report["count"], len(indices))
                self.assertEqual(report["bytes"], sum(i + 1 for i in indices))
                self.assertEqual(report["day"], "2026-12-31")

    def test_non_24_hour_day(self):
        self.day = datetime(2026, 3, 8, tzinfo=ZoneInfo("America/New_York"))
        self.setup_file("early.jpg")
        self.setup_file("late.png", 23 * 3600 - 1)
        self.setup_file("tomorrow.jpg", 23 * 3600)
        self.assertEqual(self.scan(order="today")["count"], 2)

    def test_file_type_and_privacy(self):
        for name in [
            "one.HEIC",
            "x.png",
            "pic.AVIF",
            "pic.HEIF",
            "y.jpeg",
            "P.WEBP",
            "z.JPG",
            "book.mp4",
            "foo.jpg.txt",
            ".hidden.jpg",
            "note.pdf",
        ]:
            self.setup_file(name)
        (self.folder / "link.jpg").symlink_to(self.folder / "one.HEIC")
        (self.folder / "fake.jpg").mkdir()
        os.mkfifo(self.folder / "pipe.png")
        with patch("builtins.open", side_effect=AssertionError("No files may be read")):
            r = self.scan(query="stats")
        self.assertEqual((r["count"], r["bytes"], r["items"]), (7, 861, []))
        self.assertNotIn("one.HEIC", json.dumps(r))

    def test_empty_disappeared_access_and_limits(self):
        self.assertEqual(self.scan()["count"], 0)
        for err in [PermissionError(), FileNotFoundError(), OSError()]:
            with patch.object(self, "root", side_effect=err), self.assertRaises(type(err)):
                self.scan()
        for i in range(5):
            self.setup_file(str(i) + ".jpg")
        with patch.object(photo, "MAX_ENTRIES", 4), self.assertRaises(photo.InventoryError):
            self.scan()

    def test_untrusted_name(self):
        self.setup_file("a\n\x60!\u202e\x1b[2J.jpg")
        result = self.scan()["items"][0]["name"]
        self.assertTrue(result.isprintable())
        self.assertNotIn(chr(96), result)

    def test_paging_and_changed_folder(self):
        for i in range(27):
            self.setup_file(f"photo-{i:02}.png", i // 2, i + 1)
        first = self.scan()
        pages = [first] + [self.scan(offset=o, review=first["snapshot"]) for o in ("10", "20")]
        names = [x["name"] for page in pages for x in page["items"]]
        self.assertEqual(len(names), 27)
        self.assertEqual(len(set(names)), 27)
        self.assertEqual(names[1:3], ["photo-24.png", "photo-25.png"])
        self.setup_file("a.jpg", 100)
        with self.assertRaises(photo.InventoryError):
            self.scan(offset="10", review=first["snapshot"])

    def test_invalid_before_open(self):
        for opts in [
            dict(op="find"),
            dict(path="../DCIM"),
            dict(path="/sdcard/DCIM/Camera"),
            dict(path="."),
            dict(query="open"),
            dict(command="ls"),
            dict(order="days-32"),
            dict(order="top-0"),
            dict(order="days-03"),
            dict(limit="1"),
            dict(offset="00"),
            dict(offset=0),
            dict(offset="10"),
            dict(review="b" * 64),
            dict(review="b" * 64, offset="1"),
            dict(review="b" * 64, offset="10", query="stats"),
            dict(path="DCIM/Camera/sub"),
        ]:
            with self.subTest(opts=opts), self.assertRaises(photo.InventoryError):
                self.scan(**opts)
        self.assertEqual(self.calls, 0)


if __name__ == "__main__":
    unittest.main()
