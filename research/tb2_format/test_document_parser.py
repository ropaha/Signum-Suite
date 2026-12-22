import unittest
from document_model import Document, Glyph, GlyphState, ParseStatus, TextGroup, TextLine
from document_parser import FORMATS, detect_format, parse_document


class DispatchTests(unittest.TestCase):
    def test_signatures(self):
        self.assertEqual(len(FORMATS), 11)
        for signature, name in FORMATS.items():
            with self.subTest(name=name):
                self.assertEqual(detect_format(signature), name)
                result = parse_document(signature, readers={})
                self.assertEqual(result.format_id, name)
                self.assertEqual(result.status, ParseStatus.UNSUPPORTED)
                self.assertEqual(result.diagnostics[0].code, "reader_not_implemented")

    def test_short_and_unknown(self):
        self.assertEqual(parse_document(b"").status, ParseStatus.INCOMPLETE)
        self.assertEqual(parse_document(b"abcd").status, ParseStatus.UNSUPPORTED)

    def test_dispatch(self):
        data = bytes.fromhex("1411cdab") + b"test"
        expected = Document("ABCD1114", ParseStatus.COMPLETE)
        def reader(raw):
            self.assertEqual(raw, data)
            return expected
        self.assertIs(parse_document(data, readers={"ABCD1114": reader}), expected)

    def test_default_modern_reader(self):
        result = parse_document(bytes.fromhex('1411cdab'))
        self.assertEqual(result.format_id, 'ABCD1114')
        self.assertNotEqual(result.status, ParseStatus.COMPLETE)
        self.assertNotEqual(result.status, ParseStatus.UNSUPPORTED)

    def test_wrong_format(self):
        with self.assertRaises(ValueError):
            parse_document(bytes.fromhex("1411cdab"), readers={
                "ABCD1114": lambda _: Document("ABCD0350", ParseStatus.COMPLETE)})

    def test_original_codes(self):
        glyph = Glyph(0x81, 10, 106, state=GlyphState.FALLBACK, resolved_code=0x55)
        line = TextLine("BREITNUT", 0, (glyph,))
        doc = Document("ABCD1114", ParseStatus.COMPLETE, (TextGroup(None, (line,)),))
        self.assertEqual(line.original_codes, b"\x81")
        self.assertEqual(doc.stored_count, 1)
        self.assertEqual(doc.count_state(GlyphState.FALLBACK), 1)


if __name__ == "__main__":
    unittest.main()
