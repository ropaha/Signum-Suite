import unittest
from tb2.structural_search import compile_query, search_document
from tb2.document_model import Document, ParseStatus, TextGroup, TextLine, Glyph


class StructuralSearchTests(unittest.TestCase):
    def hit(self, term, values, case=False, whole=False, status=ParseStatus.COMPLETE):
        lines = tuple(TextLine("EVA4", 0, tuple(Glyph(c, i, 1) for i, c in enumerate(value)))
                      for value in values)
        doc = Document("ABCD1114", status, (TextGroup(None, lines),))
        return search_document(doc, compile_query(term, case, whole))

    def test_case(self):
        self.assertTrue(self.hit("Hagen", [b"HaGeN"]))
        self.assertFalse(self.hit("Hagen", [b"HaGeN"], case=True))

    def test_boundaries(self):
        self.assertTrue(self.hit("Hagen", [b"(Hagen-Sued)"], whole=True))
        self.assertFalse(self.hit("Hagen", [b"Hagen_1", b"Althagen"], whole=True))

    def test_umlaut(self):
        self.assertTrue(self.hit("Müller", ["MÜLLER".encode("cp850")]))

    def test_spaces(self):
        self.assertTrue(self.hit("Hans Hagen", [b"Hans\xfaHagen"]))
        self.assertFalse(self.hit("Hans Hagen", [b"Hans", b"Hagen"]))

    def test_punctuation(self):
        self.assertTrue(self.hit("geb.", [b"geb.MUELLER"], whole=True))
        self.assertFalse(self.hit("geb.", [b"angegeb."], whole=True))

    def test_single_character(self):
        self.assertFalse(self.hit("H", [b"Henryk"], whole=True))
        self.assertTrue(self.hit("H", [b"H."], whole=True))

    def test_unreadable(self):
        self.assertIsNone(self.hit("H", [b"H"], status=ParseStatus.INCOMPLETE))
