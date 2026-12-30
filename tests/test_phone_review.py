import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import phone_review as review

META = b'{"op":"phone_review","query":"screenshots"}'
TEXT = b'{"op":"phone_review","query":"screen_text"}'


def png_header(w=1200, h=2340):
    return b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">II", w, h) + bytes(9)


class PhoneReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "sdcard"
        self.pics = self.root / "PIctures" / "ScreenShots"
        self.dcim = self.root / "dcim" / "SCREENSHOTS"
        self.pics.mkdir(parents=True)
        self.dcim.mkdir(parents=True)
        root = patch.object(review, "ROOT", self.root)
        root.start()
        self.addCleanup(root.stop)

    def fake_ocr(self, body):
        path = self.root.parent / "fake-ocr"
        path.write_text(f"#!{sys.executable} -IB\nimport sys, time\n" + body)
        path.chmod(0o700)
        return patch.object(review, "OCR", str(path))

    def test_exact_request_before_storage_access(self):
        invalid = [
            b"", b"[]", b"null", b"{}",
            b'{"op":"phone_review","query":"screen_text","path":"/other"}',
            b'{"op":"phone_review","query":"screenshots","query":"screen_text"}',
            b'{"op":"phone_review","query":["screen_text"]}',
            META.replace(b"screenshots", b"anything"),
            META.replace(b"phone_review", b"read"),
            META + b" " * 512, META + TEXT, b"\xff",
        ]
        with patch.object(review.os, "open", side_effect=AssertionError):
            for data in invalid:
                with self.subTest(data=data), self.assertRaises(review.ReviewError):
                    review.review(data)

    def test_standalone_error_one_line(self):
        proc = subprocess.run(
            [sys.executable, "-IB", review.__file__], input=b'{"path":"/private"}',
            capture_output=True, timeout=5,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stderr, b"")
        self.assertEqual(len(proc.stdout.splitlines()), 1)
        self.assertEqual(json.loads(proc.stdout), {"ok": False, "error": "Invalid phone review request"})

    def test_totals_newest_five_dedup_no_file_read(self):
        for n in range(1, 9):
            file = (self.pics if n % 2 else self.dcim) / f"{n}.JpG"
            file.write_bytes(b"a" * n)
            os.utime(file, (100 + n, 100 + n))
        os.link(self.pics / "1.JpG", self.dcim / "alias.jpg")
        (self.pics / "hidden.mp4").touch()
        (self.pics / ".hidden.png").touch()
        (self.pics / "directory.jpg").mkdir()
        (self.pics / "directory.jpg" / "nested.png").touch()
        (self.pics / "symlink.png").symlink_to(self.pics / "1.JpG")
        os.mkfifo(self.pics / "pipe.jpg")
        with patch.object(review, "image_bytes", side_effect=AssertionError), \
             patch.object(review, "extract", side_effect=AssertionError):
            result = review.review(META)
        self.assertEqual(result, dict(
            ok=True, query="screenshots", count=8, bytes=36,
            items=[dict(name=f"{n}.JpG", bytes=n, mtime=100 + n) for n in range(8, 3, -1)],
        ))

    def test_no_symlinks_at_any_level(self):
        other = self.root.parent / "private"
        (other / "Screenshots").mkdir(parents=True)
        (other / "Screenshots" / "private.png").write_bytes(png_header())
        self.pics.rmdir()
        self.pics.symlink_to(other / "Screenshots")
        self.dcim.rmdir()
        self.dcim.parent.rmdir()
        self.dcim.parent.symlink_to(other)
        self.assertEqual(review.review(META)["count"], 0)
        with self.assertRaises(review.ReviewError):
            review.review(TEXT)
        alias = self.root.parent / "alias"
        alias.symlink_to(self.root)
        with patch.object(review, "ROOT", alias), self.assertRaises(OSError):
            review.review(META)

    def test_limit_returns_no_partial_inventory(self):
        (self.pics / "photo.png").touch()
        with patch.object(review, "MAX_ENTRIES", 1), self.assertRaises(review.ReviewError):
            review.review(META)

    def test_newest_only_clean_names_and_text(self):
        old = self.pics / "old.jpg"
        old.write_bytes(b"not a valid image")
        os.utime(old, (1, 1))
        newest = self.dcim / "shot\n\x1b\u202e1.PNG"
        newest.write_bytes(png_header())
        with self.fake_ocr(
            "assert sys.argv[1:] == ['stdin','stdout','-l','eng']\n"
            "assert sys.stdin.buffer.read() == " + repr(png_header()) + "\n"
            "print('hello\\n\\x1b\\u202eworld')\n"
        ):
            result = review.review(TEXT)
        self.assertEqual(result["count"], 2)
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["name"], "shot 1.PNG")
        self.assertEqual(result["text"], "hello world")

    def test_no_fallback_to_older_image_or_text_list(self):
        old = self.pics / "old.png"
        old.write_bytes(png_header())
        os.utime(old, (1, 1))
        newest = self.dcim / "new.png"
        with patch.object(review, "extract", side_effect=AssertionError):
            for data in (b"/private.png\n", b"", png_header(12000, 4000), png_header(6000, 6000)):
                newest.write_bytes(data)
                with self.assertRaises(review.ReviewError):
                    review.review(TEXT)
            newest.write_bytes(png_header())
            with patch.object(review, "MAX_IMAGE_BYTES", 16), self.assertRaises(review.ReviewError):
                review.review(TEXT)

    def test_changed_image_not_opened_for_ocr(self):
        image = self.pics / "new.png"
        image.write_bytes(png_header())
        original = review.inventory

        def swapped(root):
            result = original(root)
            image.rename(self.root / "moved.png")
            image.symlink_to(self.root / "moved.png")
            return result

        with patch.object(review, "inventory", swapped), \
             patch.object(review, "extract", side_effect=AssertionError), self.assertRaises(OSError):
            review.review(TEXT)

    def test_jpeg_header(self):
        jpg = b"\xff\xd8\xff\xe0\0\x04xx\xff\xc2\0\x08\x08\x02\x00\x01\x00\x01"
        self.assertEqual(review.dimensions(jpg), (256, 512))
        with self.assertRaises(review.ReviewError):
            review.dimensions(jpg[:-1])

    def test_ocr_unavailable_or_excessive_output(self):
        (self.pics / "new.png").write_bytes(png_header())
        with patch.object(review, "OCR", str(self.root / "missing")), self.assertRaises(review.ReviewError):
            review.review(TEXT)
        for script in ("sys.exit(3)", "print('x' * 18000)"):
            with self.fake_ocr("sys.stdin.buffer.read()\n" + script), self.assertRaises(review.ReviewError):
                review.review(TEXT)
        with self.fake_ocr("sys.stdin.buffer.read()\nprint('a' * 3000)"):
            text = review.review(TEXT)["text"]
        self.assertEqual(len(text), 1200)
        self.assertTrue(text.endswith("…"))

    def test_timeout_kills_ocr_and_returns_json(self):
        (self.pics / "new.png").write_bytes(png_header())
        with self.fake_ocr("time.sleep(30)") as exe:
            code = (
                "import sys, signal; sys.path.insert(0,sys.argv.pop()); import phone_review as p; "
                "p.ROOT=sys.argv.pop(); p.OCR=sys.argv.pop(); "
                "alarm=signal.alarm; signal.alarm=lambda n: alarm(1 if n else 0); "
                "sys.exit(p.main())"
            )
            proc = subprocess.run(
                [sys.executable, "-IB", "-c", code, exe, str(self.root), str(Path(review.__file__).parent)],
                input=TEXT, capture_output=True, timeout=5,
            )
        self.assertEqual(proc.stderr, b"")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout), {"ok": False, "error": "Phone review timed out"})
