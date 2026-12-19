import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tb2.analyzer import analyze
from tb2.document_model import Document, Diagnostic, ParseStatus, Glyph, TextLine, TextGroup


class StructuralAnalyzerTests(unittest.TestCase):
    def test_review_policy(self):
        line = TextLine("EVA4", 0, (Glyph(65, 0, 1), Glyph(250, 1, 1)))
        docs = {
            b"empty": Document("ABCD0350", ParseStatus.COMPLETE),
            b"partial": Document("ABCD1114", ParseStatus.INCOMPLETE,
                                 diagnostics=(Diagnostic("incomplete_imagestn", "test"),)),
            b"warning": Document("ABCD0350", ParseStatus.COMPLETE,
                                 (TextGroup(None, (line,)),),
                                 (Diagnostic("glyph_count_mismatch", "test"),)),
        }
        with tempfile.TemporaryDirectory() as folder:
            for name in docs:
                (Path(folder) / (name.decode() + ".TB2")).write_bytes(name)
            details, fingerprints = [], {}
            with patch("tb2.analyzer.parse_document", side_effect=docs.__getitem__):
                report = analyze(folder, details=details, fingerprints=fingerprints)
        self.assertTrue(report["complete"])
        self.assertEqual(report["totals"]["characters"], 1)
        self.assertEqual(report["totals"]["lines"], 1)
        self.assertEqual(report["totals"]["without_lines"], 1)
        self.assertEqual(report["totals"]["unreadable"], 1)
        self.assertEqual(report["totals"]["with_warnings"], 2)
        self.assertEqual(len(details), 2)
        self.assertEqual(len(fingerprints), 2)
        self.assertEqual(report["warning_counts"]["glyph_count_mismatch"], 1)
