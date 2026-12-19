import unittest
from compare_textcounter import structural, delta
from document_model import Document, TextGroup, TextLine, Glyph, GlyphState, ParseStatus


class CounterTests(unittest.TestCase):
    def test_policies(self):
        glyphs = tuple(Glyph(code, i, 1, state=state) for i, (code, state) in enumerate(
            [(65, GlyphState.DIRECT), (97, GlyphState.FALLBACK), (90, GlyphState.MISSING),
             (66, GlyphState.UNKNOWN), (250, GlyphState.SPACE)]))
        doc = Document("ABCD1114", ParseStatus.COMPLETE,
                       (TextGroup(None, (TextLine("f", 0, glyphs), TextLine("empty", 5))),))
        comp, valid, unknown, lines = structural(doc)
        self.assertEqual(dict(comp), {"F": 4})
        self.assertEqual(dict(valid), {"F": 2})
        self.assertEqual(dict(unknown), {"F": 1})
        self.assertEqual(lines, 1)

    def test_ancient_space(self):
        doc = Document("FA408904", ParseStatus.COMPLETE,
                       (TextGroup(None, (TextLine("f", 0, (Glyph(32, 0, 1, state=GlyphState.SPACE),)),)),))
        comp, valid, unknown, lines = structural(doc)
        self.assertEqual(dict(comp), {"F": 0})
        self.assertEqual(dict(valid), {"F": 0})
        self.assertEqual(lines, 1)

    def test_delta(self):
        self.assertEqual(delta({"A": 2, "B": 1}, {"A": 3, "C": 1}), {"A": 1, "B": -1, "C": 1})


if __name__ == "__main__":
    unittest.main()
