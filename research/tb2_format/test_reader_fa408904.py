import unittest
from document_parser import parse_document
from document_model import ParseStatus, GlyphKind


def sample():
    header = bytearray(77)
    header[:4] = bytes.fromhex("048940fa")
    header[28:30] = bytes((1, 10))
    header[30:40] = b"stn\\S6.STN"
    line = bytearray(97)
    line[:8] = bytes((7,)) + b"GROTESK"
    line[13] = line[73] = 2
    line[14:16] = bytes((65, 0xfa))
    line[78] = 1
    glyphs = bytearray(48)
    for q, code in ((0, 65), (24, 0xfa)):
        glyphs[q] = code
        glyphs[q+5] = 1
        glyphs[q+10] = glyphs[q+16] = 0x81
    return bytes(header + line + glyphs)


class AncientReaderTests(unittest.TestCase):
    def test_complete(self):
        raw = sample()
        doc = parse_document(raw)
        self.assertEqual(doc.format_id, "FA408904")
        self.assertEqual(doc.status, ParseStatus.COMPLETE)
        self.assertEqual(doc.text_end, len(raw))
        self.assertEqual(doc.lines[0].font, "GROTESK")
        self.assertEqual(doc.lines[0].original_codes, bytes((65, 0xfa)))
        self.assertEqual([g.offset for g in doc.glyphs], [174, 198])
        self.assertTrue(all(g.size == 24 and g.kind == GlyphKind.ORDINARY for g in doc.glyphs))
        self.assertIsNone(doc.expected_glyphs)

    def test_truncated(self):
        raw = sample()
        for n in (4, 76, 80, len(raw)-1):
            self.assertEqual(parse_document(raw[:n]).status, ParseStatus.INCOMPLETE)

    def test_duplicate_text_mismatch(self):
        raw = bytearray(sample())
        raw[174] = 66
        doc = parse_document(bytes(raw))
        self.assertEqual(doc.status, ParseStatus.INVALID)
        self.assertEqual(doc.diagnostics[0].code, "text_mismatch")

    def test_unknown_layout(self):
        raw = bytearray(sample())
        raw[179] = 0
        self.assertEqual(parse_document(bytes(raw)).status, ParseStatus.UNSUPPORTED)
        raw = bytearray(sample())
        raw[28] = 2
        self.assertEqual(parse_document(bytes(raw)).status, ParseStatus.UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()
