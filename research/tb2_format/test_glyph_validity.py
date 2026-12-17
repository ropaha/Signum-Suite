import unittest
from document_model import Document, Glyph, GlyphState as S, ParseStatus, TextGroup, TextLine
from glyph_validity import classify_code, classify_document


class ValidityTests(unittest.TestCase):
    def test_direct_and_space(self):
        self.assertEqual(classify_code("F", 65, {"f": [{65}]}, set()), (S.DIRECT, 65))
        self.assertEqual(classify_code("F", 250, {}, set()), (S.SPACE, None))

    def test_replacements(self):
        for code in (0x81, 0x9a):
            self.assertEqual(classify_code("BREITNUT", code, {"breitnut": [{85}]}, set()), (S.FALLBACK, 85))
        self.assertEqual(classify_code("F", 97, {"f": [{65}]}, set()), (S.FALLBACK, 65))

    def test_missing_and_unknown(self):
        self.assertEqual(classify_code("F", 65, {"f": [{66}]}, set()), (S.MISSING, None))
        self.assertEqual(classify_code("F", 65, {}, set()), (S.UNKNOWN, None))
        self.assertEqual(classify_code("F", 97, {"f": [{65}, {97}]}, set()), (S.UNKNOWN, None))

    def test_grotesk2(self):
        for code in (0x73, 0x3f):
            self.assertEqual(classify_code("GROTESK2", code, {"grotesk2": [{83}]}, {"grotesk2"}), (S.MISSING, None))

    def test_document(self):
        g = Glyph(0x81, 10, 106)
        doc = Document("ABCD1114", ParseStatus.COMPLETE, (TextGroup(None, (TextLine("BREITNUT", 0, (g,)),)),))
        result = classify_document(doc, {"breitnut": [{85}]}, set())
        self.assertEqual(doc.glyphs[0].state, S.UNCHECKED)
        self.assertEqual(result.glyphs[0].resolved_code, 85)
        self.assertEqual(result.glyphs[0].code, 0x81)
        self.assertEqual(result.stored_count, doc.stored_count)

    def test_ancient_space(self):
        for fmt, expected in (("FA408904", S.SPACE), ("ABCD0350", S.UNKNOWN), ("ABCD1114", S.UNKNOWN)):
            with self.subTest(fmt=fmt):
                doc = Document(fmt, ParseStatus.COMPLETE, (TextGroup(None, (
                    TextLine("GROTESK", 0, (Glyph(0x20, 174, 24), Glyph(65, 198, 24))),)),))
                result = classify_document(doc, {"ablage\\grotesk": [{65}]}, set())
                self.assertEqual(result.glyphs[0].state, expected)
                self.assertEqual(result.glyphs[1].state, S.UNKNOWN)
                self.assertEqual(result.lines[0].original_codes, b" A")

    def test_incomplete(self):
        doc = Document("ABCD1114", ParseStatus.INCOMPLETE)
        self.assertIs(classify_document(doc, {}, set()), doc)


if __name__ == "__main__":
    unittest.main()
