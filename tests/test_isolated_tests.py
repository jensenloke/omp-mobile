import json
import os
import sys
import unittest
from unittest.mock import patch
import isolated_tests as runner


def project(test_source, main_source="def add(a, b): return a + b\n"):
    return {"files": {"main.py": main_source, "test_main.py": test_source}, "test": "test_main.py"}


class ValidationTests(unittest.TestCase):
    def test_valid(self):
        p = project("import unittest\n")
        self.assertEqual(runner.validate(p), p)

    def test_rejects_path_traversal_and_missing_test(self):
        for p in [
            {"files": {"../test_bad.py": ""}, "test": "../test_bad.py"},
            {"files": {"test_good.py": ""}, "test": "missing.py"},
            {"files": {"test_good.py": ""}, "test": "test_good.py", "x": 1},
            {"files": {"test_good.py": "x" * (128 * 1024 + 1)}, "test": "test_good.py"},
        ]:
            with self.subTest(p=str(p)[:90]), self.assertRaises(ValueError):
                runner.validate(p)

    def test_non_linux_fails_closed(self):
        with patch.object(runner.sys, "platform", "darwin"):
            with self.assertRaises(RuntimeError):
                runner.run(project(""))


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux seccomp required")
class SandboxTests(unittest.TestCase):
    def test_passing_and_failed_assertion(self):
        src = "import unittest\nfrom main import add\nclass T(unittest.TestCase):\n def test_add(self): self.assertEqual(add(1,2), EXPECTED)\n"
        good = runner.run(project(src.replace("EXPECTED", "3")))
        self.assertTrue(good["ok"], good)
        self.assertIn("Ran 1 test", good["output"])
        bad = runner.run(project(src.replace("EXPECTED", "4")))
        self.assertFalse(bad["ok"], bad)
        self.assertIn("FAIL", bad["output"])

    def test_denies_files_network_and_process(self):
        source = """import unittest, os, ctypes, errno
class T(unittest.TestCase):
 def test_cannot_open_read_or_write(self):
  for flags in (os.O_RDONLY, os.O_WRONLY | os.O_CREAT):
   with self.assertRaises(PermissionError): os.open("/tmp/sandbox-escape-test", flags, 0o600)
 def test_cannot_create_socket(self):
  libc=ctypes.CDLL(None, use_errno=True)
  self.assertEqual(libc.socket(2, 1, 0), -1)
  self.assertEqual(ctypes.get_errno(), errno.EPERM)
 def test_cannot_start_process(self):
  with self.assertRaises(PermissionError): os.fork()
  with self.assertRaises(PermissionError): os.execv("/bin/true", ["true"])
"""
        result = runner.run(project(source))
        self.assertTrue(result["ok"], result)
        self.assertIn("Ran 3 tests", result["output"])
        self.assertFalse(os.path.exists("/tmp/sandbox-escape-test"))

    def test_user_source_cannot_execute_before_filter(self):
        source = """import os
os.open("/tmp/sandbox-precompile-escape", os.O_WRONLY | os.O_CREAT, 0o600)
"""
        result = runner.run(project(source))
        self.assertFalse(result["ok"], result)
        self.assertIn("PermissionError", result["output"])
        self.assertFalse(os.path.exists("/tmp/sandbox-precompile-escape"))

    def test_empty_exit_is_not_a_pass(self):
        self.assertFalse(runner.run(project("import os; os._exit(0)"))["ok"])

    def test_zero_tests_are_rejected(self):
        result = runner.run(project("import unittest\n"))
        self.assertFalse(result["ok"], result)
        self.assertIn("No tests discovered", result["output"])

    def test_unbounded_loop_is_stopped(self):
        result = runner.run(project("while True: pass\n"))
        self.assertFalse(result["ok"], result)
        self.assertTrue(result["timeout"] or result["exit_code"] != 0, result)

    def test_output_is_bounded(self):
        result = runner.run(project('import os\nwhile True: os.write(1, b"x" * 8192)\n'))
        self.assertFalse(result["ok"], result)
        self.assertTrue(result["output_limited"], result)
        self.assertLessEqual(len(result["output"].encode()), runner.MAX_OUTPUT)


if __name__ == "__main__":
    unittest.main()
