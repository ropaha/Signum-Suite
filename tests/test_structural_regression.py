import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from tools.Signum_Regressiontester import scan, compare, validate_reference


class StructuralRegressionTests(unittest.TestCase):
    def test_old_reference_rejected(self):
        for mode in ("fast", "full"):
            with self.assertRaises(ValueError):
                validate_reference({"schema": 1, "mode": mode})

    def test_wrong_mode_rejected(self):
        with self.assertRaises(ValueError):
            validate_reference({"schema": 2, "mode": "fast"})

    def test_repeat_scan(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "empty.TB2").write_bytes(bytes.fromhex("5003cdab") + bytes(32))
            (root / "partial.TB2").write_bytes(bytes.fromhex("1411cdab"))
            with patch("tools.Signum_Regressiontester.load_catalog", return_value=None):
                a = scan(root, "structure", threading.Event(), lambda event: None)
                b = scan(root, "structure", threading.Event(), lambda event: None)
            self.assertEqual(a["schema"], 2)
            self.assertEqual(a["files"]["empty.TB2"]["status"], "Leer")
            self.assertEqual(a["files"]["partial.TB2"]["status"], "Prüfen")
            self.assertEqual(compare(a, b), [])
            self.assertIn("tb2/document_parser.py", a["parser_hashes"])

    def test_cancel(self):
        with tempfile.TemporaryDirectory() as folder:
            stop = threading.Event()
            stop.set()
            with patch("tools.Signum_Regressiontester.load_catalog", return_value=None):
                self.assertIsNone(scan(Path(folder), "structure", stop, lambda event: None))
