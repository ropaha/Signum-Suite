import unittest
from unittest.mock import patch
from tb2.counter import structural_counter_lines, count_characters
from tb2.document_model import Document, Diagnostic, Glyph, TextLine, TextGroup, ParseStatus


class StructuralCounterTests(unittest.TestCase):
    def lines(self, fmt, status, codes=b"", diagnostics=()):
        line = TextLine("EVA4", 0, tuple(Glyph(c, i, 1) for i, c in enumerate(codes)))
        doc = Document(fmt, status, (TextGroup(None, (line, TextLine("EMPTY", 0))),), diagnostics)
        with patch("tb2.document_parser.parse_document", return_value=doc):
            return structural_counter_lines(b"")

    def test_spaces(self):
        lines, warnings = self.lines("ABCD1114", ParseStatus.COMPLETE, b"A\xfaB")
        self.assertEqual(lines, [("EVA4", b"A\xfaB")])
        self.assertEqual(count_characters(lines), 2)
        self.assertFalse(warnings)

    def test_ancient_spaces(self):
        lines, _ = self.lines("FA408904", ParseStatus.COMPLETE, b"A B")
        self.assertEqual(count_characters(lines), 2)

    def test_empty(self):
        self.assertEqual(self.lines("ABCD1114", ParseStatus.COMPLETE), ([], []))

    def test_incomplete(self):
        lines, warnings = self.lines("ABCD1114", ParseStatus.INCOMPLETE, b"A")
        self.assertFalse(lines)
        self.assertTrue(warnings)

    def test_diagnostic(self):
        lines, warnings = self.lines("ABCD0350", ParseStatus.COMPLETE, b"A",
                                     (Diagnostic("glyph_count_mismatch", "test"),))
        self.assertEqual(count_characters(lines), 1)
        self.assertTrue(warnings)
