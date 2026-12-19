import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from tools.Signum_Regressiontester import App, scan, compare, validate_reference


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


    def test_reference_validation_distinguishes_reports(self):
        valid = dict(schema=2, mode="structure", root="test", version="2.5.1-dev", files={})
        validate_reference(valid)
        with patch("tools.Signum_Regressiontester.tr", side_effect=lambda text: text):
            for payload, message in (
                (dict(current=valid, changes=[]), "Vergleichsbericht"),
                (dict(report_type="compact_comparison", current={}, changes=[]), "Kompaktbericht"),
                (dict(schema=1, mode="fast"), "Erkennungsmethode"),
                ([], "keine gültige Referenz"),
                (dict(valid, files=[]), "keine gültige Referenz"),
            ):
                with self.subTest(payload=payload), self.assertRaisesRegex(ValueError, message):
                    validate_reference(payload)

    def test_export_comparison_as_reference(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "source"
            root.mkdir()
            target = Path(folder) / "reference.json"
            current = dict(schema=2, mode="structure", root=str(root),
                           version="2.5.1-dev", files={}, parser_hashes={"parser": "hash"},
                           glyph_validation={"enabled": True}, resource_check={"complete": True})
            report = dict(reference_version="old", current=current, changes=[])
            app = Mock()
            app.running = False
            app.result = report
            app.source = root
            with patch("tools.Signum_Regressiontester.filedialog.asksaveasfilename", return_value=str(target)) as dialog, \
                 patch("tools.Signum_Regressiontester.remember_export_folder"), \
                 patch("tools.Signum_Regressiontester.tr", side_effect=lambda text: text):
                App.export(app, as_reference=True)
            saved = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(saved, current)
            validate_reference(saved)
            self.assertEqual(app.result, report)
            self.assertRegex(dialog.call_args.kwargs["initialfile"], r"^Referenz-\d{4}-\d{2}-\d{2}-\d{2}-\d{2}\.json$")
