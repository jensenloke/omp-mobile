import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import inventory


class InventoryTest(unittest.TestCase):
    def test_source_and_validation(self):
        with TemporaryDirectory() as d:
            primary, fallback = Path(d) / "snapshot", Path(d) / "legacy"
            with patch.multiple(inventory, SNAPSHOT=primary, TERMUX_SNAPSHOT=fallback):
                self.assertEqual(inventory.apps(count=True), "No local app inventory available.")
                fallback.write_text(json.dumps({"time": 0, "apps": [{"name":"Maps","id":"org.maps"}]}))
                self.assertIn("1 entry", inventory.apps(count=True))
                self.assertEqual(json.loads(inventory.apps("maps"))["matches"], 1)
                primary.write_text(json.dumps({"time": 0, "apps":[]}))
                self.assertIn("0 entries", inventory.apps(count=True))
                for malformed in ["{", "null", '{"time":0,"apps":[{}]}']:
                    primary.write_text(malformed)
                    self.assertEqual(inventory.apps(count=True), "App inventory unavailable.")
