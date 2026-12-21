import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'runtime'))
import file_search as fs

class SearchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'sub').mkdir()
        (self.root / 'sub' / 'a.txt').write_text('hello\nworld')
        (self.root / 'b.txt').write_text('larger content here')
        (self.root / 'escape').symlink_to('/etc', target_is_directory=True)
        os.mkfifo(self.root / 'pipe.txt')
        self.p = patch.object(fs, 'root', side_effect=lambda _: os.open(self.root, fs.DIR))
        self.p.start()
    def tearDown(self):
        self.p.stop(); self.tmp.cleanup()
    def test_find_order_and_symlink(self):
        result = fs.find({'op':'find', 'path':'.', 'query':'.txt', 'order':'largest', 'limit':'2'})
        self.assertEqual([x['path'] for x in result['matches']], ['b.txt', 'sub/a.txt'])
    def test_extract_and_reject_escape(self):
        self.assertEqual(fs.extract({'op':'extract', 'path':'sub/a.txt', 'query':'world'})['text'], 'world')
        for name in ['../etc/passwd', 'escape/passwd', 'pipe.txt']:
            with self.assertRaises((ValueError, OSError)):
                fs.extract({'op':'extract', 'path':name})
    def test_oversize(self):
        (self.root / 'big.txt').write_bytes(b'x' * (fs.MAX_FILE + 1))
        with self.assertRaises(ValueError): fs.extract({'op':'extract', 'path':'big.txt'})

if __name__ == '__main__': unittest.main()

class QueryMatchingTests(unittest.TestCase):
    def test_extension_and_images(self):
        self.assertTrue(fs.matches_query('Invoice.PDF', '.pdf'))
        self.assertFalse(fs.matches_query('invoice.pdf.bak', '.pdf'))
        self.assertTrue(fs.matches_query('photo.JPEG', '@images'))
        self.assertFalse(fs.matches_query('photo.jpg.txt', '@images'))
        self.assertTrue(fs.matches_query('invoice.pdf', 'voice'))
