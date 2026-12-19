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


    def test_validated_scan_compares_with_old_reference(self):
        from tb2.document_model import Diagnostic, Document, Glyph, ParseStatus, TextGroup, TextLine
        from tb2.glyph_validation import index_fonts

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "test.TB2").write_bytes(bytes.fromhex("5003cdab"))
            line = TextLine("A", 0, (Glyph(65, 0, 80), Glyph(44, 80, 80)))
            doc = Document("ABCD0350", ParseStatus.COMPLETE,
                           (TextGroup(0, (line,)),),
                           (Diagnostic("glyph_count_mismatch", "test"),),
                           expected_glyphs=1)
            index = index_fonts([dict(path="FNT/A.FN3", character_codes=[65])])
            with patch("tools.Signum_Regressiontester.load_catalog", return_value=None), \
                 patch("tb2.document_parser.parse_document", return_value=doc), \
                 patch("tools.Signum_Regressiontester.font_index_for_catalog", side_effect=[None, index]):
                old = scan(root, "structure", threading.Event(), lambda event: None)
                new = scan(root, "structure", threading.Event(), lambda event: None)
            self.assertFalse(old["glyph_validation"]["enabled"])
            self.assertTrue(new["glyph_validation"]["enabled"])
            self.assertEqual(new["files"]["test.TB2"]["fonts"], {"A": 1})
            self.assertEqual(old["files"]["test.TB2"]["fonts"], {"A": 2})
            self.assertEqual(compare(old, new)[0]["category"], "Neu erkannt")
            self.assertIn("tb2/glyph_validation.py", new["parser_hashes"])
