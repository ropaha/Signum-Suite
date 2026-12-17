import unittest
from tb2.document_parser import FORMATS, detect_format, parse_document
from tb2.document_model import ParseStatus


class StructuralParserTests(unittest.TestCase):
    def test_short(self):
        self.assertEqual(parse_document(b"").status, ParseStatus.INCOMPLETE)

    def test_unknown(self):
        self.assertEqual(parse_document(b"abcd").status, ParseStatus.UNSUPPORTED)

    def test_all_signatures(self):
        self.assertEqual(len(FORMATS), 11)
        for magic, fmt in FORMATS.items():
            with self.subTest(fmt=fmt):
                self.assertEqual(detect_format(magic), fmt)
                doc = parse_document(magic)
                self.assertEqual(doc.format_id, fmt)
                self.assertNotEqual(doc.status, ParseStatus.COMPLETE)

    def test_empty_historical(self):
        data = bytes.fromhex("5003cdab") + bytes(32)
        doc = parse_document(data)
        self.assertEqual(doc.status, ParseStatus.COMPLETE)
        self.assertEqual(doc.stored_count, 0)
        self.assertEqual(doc.text_end, len(data))

    def test_no_fallback(self):
        doc = parse_document(bytes.fromhex("1411cdab"), readers={})
        self.assertEqual(doc.status, ParseStatus.UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()
