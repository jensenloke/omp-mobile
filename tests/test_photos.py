import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import workbench


class PhotoTests(unittest.TestCase):
    def test_original_request_returns_sizes_and_names_in_one_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for n in range(7):
                path = root / f"{n}.JPG"
                path.write_bytes(b"x" * n)
                os.utime(path, (100 + n, 100 + n))
            (root / "other.mp4").touch()
            (root / ".hidden.jpg").touch()
            (root / "link.jpg").symlink_to(root / "6.JPG")
            (root / "dir.jpg").mkdir()
            lookup = workbench.latest_photos
            with patch.object(workbench, "latest_photos", side_effect=lambda _, n: lookup(root, n)):
                rows = json.loads(workbench.dispatch({"command": "ls -t /sdcard/DCIM/Camera | head -5"}))
            self.assertEqual(rows, [{"name": f"{n}.JPG", "bytes": n} for n in range(6, 1, -1)])

    def test_unapproved_commands_do_not_run(self):
        for suffix in ["0", "11", "5; id", "5\nwhoami", "5 > file"]:
            with self.assertRaises(ValueError):
                workbench.dispatch({"command": "ls -t /sdcard/DCIM/Camera | head -" + suffix})

    def test_no_symlinked_camera_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            link = Path(folder) / "camera"
            link.symlink_to(folder)
            with self.assertRaises(OSError):
                workbench.latest_photos(link, 5)

    def test_largest_is_bounded_and_not_most_recent(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for n in range(1, 15):
                path = root / f"{n}.jpg"
                path.write_bytes(b"x" * n)
                os.utime(path, (100 - n, 100 - n))
            (root / "large.mp4").write_bytes(b"y" * 500)
            (root / "link.jpg").symlink_to(root / "14.jpg")
            camera = {"op":"list","path":"/sdcard/DCIM/Camera","query":"largest"}
            lookup = workbench.latest_photos
            with patch.object(workbench, "latest_photos", side_effect=lambda _, n, **kw: lookup(root, n, **kw)):
                rows = json.loads(workbench.dispatch(camera))
            self.assertEqual([r["bytes"] for r in rows], list(range(14,4,-1)))
