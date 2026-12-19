import unittest
from collections import Counter
from compare_analyzer import structural, transition, accumulate
from document_model import Document, TextGroup, TextLine, Glyph, Diagnostic, ParseStatus


class AnalyzerTests(unittest.TestCase):
    def test_empty_complete(self):
        row, lines = structural(Document("ABCD1114", ParseStatus.COMPLETE))
        self.assertTrue(row["without_lines"])
        self.assertFalse(row["review"])
        self.assertEqual(row["characters"], 0)

    def test_incomplete(self):
        row, lines = structural(Document("ABCD1114", ParseStatus.INCOMPLETE))
        self.assertTrue(row["review"])
        self.assertFalse(row["without_lines"])
        self.assertIsNone(row["characters"])
        totals = Counter()
        accumulate(totals, row)
        self.assertEqual(totals["unreadable"], 1)

    def test_warning(self):
        row, _ = structural(Document("ABCD0350", ParseStatus.COMPLETE,
                                     diagnostics=(Diagnostic("glyph_count_mismatch", "test"),)))
        self.assertTrue(row["review"])

    def test_count(self):
        doc = Document("FA408904", ParseStatus.COMPLETE,
                       (TextGroup(None, (TextLine("F", 0, (Glyph(65, 1, 1), Glyph(32, 2, 1))),
                                         TextLine("F", 3))),))
        row, _ = structural(doc)
        self.assertEqual((row["characters"], row["lines"]), (1, 1))

    def test_transitions(self):
        for a, b, expected in ((True, True, "retained"), (True, False, "resolved"),
                               (False, True, "new"), (False, False, "neither")):
            self.assertEqual(transition({"review": a}, {"review": b}), expected)


if __name__ == "__main__":
    unittest.main()
