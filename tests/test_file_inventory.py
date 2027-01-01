"""Disposable synthetic folders only."""

import json, os, sys, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
import file_inventory as files
import patch_file_inventory
import patch_photo_inventory
from photo_inventory import FOLDERS, InventoryError

NOW = datetime(2027, 1, 1, 13, tzinfo=ZoneInfo("Asia/Singapore"))
MIDNIGHT = NOW.replace(hour=0)


class Files(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)

    def put(self, name, seconds=3600, size=7):
        f = self.folder / name
        f.write_bytes(b"x" * size)
        t = MIDNIGHT.timestamp() + seconds
        os.utime(f, (t, t))

    def scan(self, kind="video", mode="list", **kw):
        request = dict(op="file_inventory", path="Download", query=mode + "." + kind,
                       order="all", limit="10", offset="0", review="start")
        return files.inventory(
            {**request, **kw}, clock=lambda: NOW,
            open_folder=lambda path: os.open(self.folder, os.O_DIRECTORY | os.O_RDONLY),
        )

    def names(self, **kw):
        return sorted(x["name"] for x in self.scan(**kw)["items"])

    def test_each_type_and_folder_in_a_mixed_folder(self):
        for name in ["a.MP4", "b.mov", "c.m4a", "d.mp3", "e.pdf", "f.xlsx", "g.csv", "h.docx",
                     "i.jpg", "j.mp4.txt", ".k.mp4", "l.apk"]:
            self.put(name)
        (self.folder / "dir.mp4").mkdir()
        (self.folder / "link.mp4").symlink_to(self.folder / "a.MP4")
        (self.folder / "sub").mkdir()
        (self.folder / "sub/deep.mp4").write_text("x")
        expected = {
            "video": ["a.MP4", "b.mov"], "audio": ["c.m4a", "d.mp3"],
            "document": ["e.pdf", "f.xlsx", "g.csv", "h.docx", "j.mp4.txt"],
            "spreadsheet": ["f.xlsx", "g.csv"], "pdf": ["e.pdf"],
        }
        for kind, names in expected.items():
            for path in FOLDERS:
                with self.subTest(kind=kind, path=path):
                    self.assertEqual(self.names(kind=kind, path=path), names)
                    report = self.scan(kind=kind, mode="stats", path=path)
                    self.assertEqual((report["count"], report["bytes"], report["items"]),
                                     (len(names), 7 * len(names), []))

    def test_empty_missing_and_denied(self):
        self.assertEqual(self.scan()["count"], 0)
        for error, word in [(FileNotFoundError, "missing"), (PermissionError, "access")]:
            def fail(path):
                raise error
            with self.assertRaises(error):
                files.inventory(dict(op="file_inventory", path="Documents", query="stats.audio",
                                     order="all", limit="10", offset="0", review="start"),
                                open_folder=fail, clock=lambda: NOW)

    def test_day_boundaries(self):
        for name, seconds in [("now.mp4", 0), ("late.mp4", -1), ("early.mp4", -86400), ("old.mp4", -86401),
                              ("three.mp4", -2 * 86400), ("four.mp4", -2 * 86400 - 1)]:
            self.put(name, seconds)
        self.assertEqual(self.names(order="today"), ["now.mp4"])
        self.assertEqual(self.names(order="yesterday"), ["early.mp4", "late.mp4"])
        self.assertEqual(self.names(order="recent"), ["early.mp4", "late.mp4", "now.mp4", "old.mp4", "three.mp4"])

    def test_pages_and_changed_contents(self):
        for i in range(23):
            self.put(f"{i:02}.mp3", i)
        first = self.scan(kind="audio")
        second = self.scan(kind="audio", offset="10", review=first["snapshot"])
        third = self.scan(kind="audio", offset="20", review=first["snapshot"])
        self.assertEqual([len(p["items"]) for p in (first, second, third)], [10, 10, 3])
        self.put("new.mp3")
        with self.assertRaisesRegex(InventoryError, "changed"):
            self.scan(kind="audio", offset="10", review=first["snapshot"])

    def test_closed_arguments(self):
        for change in [dict(query="list"), dict(query="list.image"), dict(query="find.video"),
                       dict(path="."), dict(order="week"), dict(limit="11"), dict(offset="5"),
                       dict(op="photo_inventory"), dict(extra="x")]:
            with self.subTest(change=change), self.assertRaises(InventoryError):
                self.scan(**change)

    def test_both_sides_share_the_extension_lists(self):
        js = (ROOT / "src/file-kinds.js").read_text()
        for suffixes in files.KINDS.values():
            for s in suffixes:
                self.assertIn(f"'{s}'", js)


class PhoneFixtures(unittest.TestCase):
    def test_expected_answers_match_the_reader(self):
        sys.path.insert(0, str(ROOT / "experiments/files"))
        import fixtures
        with tempfile.TemporaryDirectory() as name:
            card = Path(name) / "card"
            rows = fixtures.create(card, Path(name) / "lab", NOW)
            for folder in FOLDERS:
                for kind in ("video", "audio", "document", "spreadsheet"):
                    for period in ("today", "all"):
                        report = files.inventory(
                            dict(op="file_inventory", path=folder, query="stats." + kind, order=period,
                                 limit="10", offset="0", review="start"),
                            clock=lambda: NOW,
                            open_folder=lambda p: os.open(card / p, os.O_DIRECTORY | os.O_RDONLY))
                        want = fixtures.expected(rows, folder, kind, period == "today")
                        self.assertEqual((report["count"], report["bytes"]),
                                         (len(want), sum(r["size"] for r in want)))
                        self.assertTrue(want)


class Patch(unittest.TestCase):
    def test_branch_echoes_only_a_closed_proposal(self):
        import uuid
        source = (b"def f(args, schema, props, messages):\n" + patch_file_inventory.INSERT +
                  patch_photo_inventory.INSERT + b"    return None\n")
        scope = {"json": json, "uuid": uuid}
        exec(source, scope)
        args = dict(op="file_inventory", path="Download", query="list.video", order="today",
                    limit="10", offset="0", review="start")

        def call(a):
            return scope["f"](
                a, dict.fromkeys(["type", "properties", "required", "additionalProperties"]),
                {k: {"type": "string", "enum": [v]} for k, v in a.items()},
                [{"content": "Call workbench with exactly these arguments. " + json.dumps(a, separators=(",", ":"))}])

        self.assertEqual(json.loads(call(args)[1]["function"]["arguments"]), args)
        page = {**args, "offset": "10", "review": "a" * 64}
        self.assertTrue(call(page))
        for bad in [dict(query="list"), dict(query="rm.video"), dict(path="."), dict(offset="5")]:
            self.assertIsNone(call({**args, **bad}))
        self.assertIsNone(call({**page, "query": "stats.video"}))


if __name__ == "__main__":
    unittest.main()
