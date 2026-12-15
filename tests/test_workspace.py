import hashlib
import os
from pathlib import Path
import tempfile
import unittest

from workspace import Workspace, WorkspaceError, MAX_BYTES


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "lab"
        self.root.mkdir()
        self.ws = Workspace(self.root)
        self.addCleanup(self.ws.close)

    def run_op(self, op, path, **kwargs):
        return self.ws.run(dict(op=op, path=path, **kwargs))

    def test_create_read_replace_and_conflict(self):
        self.run_op("mkdir", "project")
        initial = self.run_op("write", "project/a.py", content="x = 1\n", expected_sha256=None)
        read = self.run_op("read", "project/a.py")
        self.assertEqual(read["sha256"], initial["sha256"])
        os.chmod(self.root / "project/a.py", 0o755)
        updated = self.run_op("replace", "project/a.py", old="1", new="2", expected_sha256=read["sha256"])
        self.assertEqual(self.run_op("read", "project/a.py")["content"], "x = 2\n")
        self.assertEqual(os.stat(self.root / "project/a.py").st_mode & 0o777, 0o755)
        self.assertNotEqual(updated["sha256"], read["sha256"])
        with self.assertRaises(WorkspaceError):
            self.run_op("replace", "project/a.py", old="2", new="3", expected_sha256=read["sha256"])
        with self.assertRaises(FileExistsError):
            self.run_op("write", "project/a.py", content="overwrite", expected_sha256=None)
        self.assertEqual((self.root / "project/a.py").read_text(), "x = 2\n")

    def test_paths_and_link_escape(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "secret.py").write_text("secret")
        (self.root / "escape").symlink_to(outside, target_is_directory=True)
        (self.root / "link.py").symlink_to(outside / "secret.py")
        os.link(outside / "secret.py", self.root / "hardlink.py")
        for target in [
            "../outside/secret.py",
            "/etc/passwd",
            ".git/config",
            "escape/secret.py",
            "link.py",
            "hardlink.py",
        ]:
            with self.subTest(target=target):
                with self.assertRaises((WorkspaceError, OSError)):
                    self.run_op("read", target)
        with self.assertRaises((WorkspaceError, OSError)):
            self.run_op("write", "escape/new.py", content="bad", expected_sha256=None)
        self.assertFalse((outside / "new.py").exists())

    def test_limits_and_file_types(self):
        for filename in ["a.bin", ".env", "a.py/../b.py"]:
            with self.subTest(filename=filename), self.assertRaises(WorkspaceError):
                self.run_op("write", filename, content="x", expected_sha256=None)
        with self.assertRaises(WorkspaceError):
            self.run_op("write", "big.txt", content="x" * (MAX_BYTES + 1), expected_sha256=None)
        (self.root / "binary.txt").write_bytes(b"\xff")
        with self.assertRaises(WorkspaceError):
            self.run_op("read", "binary.txt")
        (self.root / "nul.txt").write_bytes(b"\x00")
        with self.assertRaises(WorkspaceError):
            self.run_op("read", "nul.txt")

    def test_list_filters_and_replace_match(self):
        (self.root / "a.py").write_text("aa")
        (self.root / ".env").write_text("secret")
        (self.root / "private.bin").write_text("secret")
        (self.root / "loop.py").symlink_to("a.py")
        (self.root / "source").mkdir()
        entries = self.run_op("list", ".")["entries"]
        self.assertEqual([e["name"] for e in entries], ["a.py", "source"])
        sha = hashlib.sha256(b"aa").hexdigest()
        with self.assertRaises(WorkspaceError):
            self.run_op("replace", "a.py", old="a", new="x", expected_sha256=sha)
        self.assertEqual((self.root / "a.py").read_text(), "aa")


if __name__ == "__main__":
    unittest.main()
