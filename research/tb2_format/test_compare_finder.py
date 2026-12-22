import unittest
from compare_finder import pattern, matches, texts
from document_model import Document, TextGroup, TextLine, Glyph, ParseStatus


class FinderTests(unittest.TestCase):
    def test_case(self):
        self.assertTrue(matches([("F", "HaGeN")], pattern("hagen", False, True)))
        self.assertFalse(matches([("F", "HaGeN")], pattern("hagen", True, True)))

    def test_boundaries(self):
        for value in ("Hagen-Süd", "(Hagen)", "Hagen"):
            self.assertTrue(matches([("F", value)], pattern("Hagen", False, True)))
        for value in ("Hagenow", "Hagen_1", "Althagen"):
            self.assertFalse(matches([("F", value)], pattern("Hagen", False, True)))
            self.assertTrue(matches([("F", value)], pattern("Hagen", False, False)))

    def test_umlauts(self):
        self.assertTrue(matches([("F", "MÜLLER")], pattern("Müller", False, True)))

    def test_line_boundary(self):
        self.assertFalse(matches([("F", "Hans"), ("F", "Hagen")], pattern("Hans Hagen", False, False)))

    def test_decode(self):
        codes = b"M\x81ller\xfaHagen"
        doc = Document("ABCD1114", ParseStatus.COMPLETE,
                       (TextGroup(None, (TextLine("F", 0, tuple(Glyph(c,i,1) for i,c in enumerate(codes))),)),))
        self.assertEqual(texts(doc), [("F", "Müller Hagen")])


if __name__ == "__main__":
    unittest.main()
