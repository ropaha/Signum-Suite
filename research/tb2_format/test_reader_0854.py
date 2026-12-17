import struct
import unittest
from reader_0854 import read_glyph
from document_model import GlyphKind


def record(n, code, options=0x040f):
    d = bytearray(149+n)
    struct.pack_into("<I", d, 36, options)
    struct.pack_into("<I", d, 69, n)
    d[77+n] = code
    return bytes(d)


class HistoricalGlyphTests(unittest.TestCase):
    def test_verified_cases(self):
        for n, code in ((25, 44), (290, 52), (1090, 82)):
            with self.subTest(n=n):
                d = record(n, code)
                g = read_glyph(b"prefix"+d, 6, len(d))
                self.assertEqual((g.code, g.offset, g.size, g.kind),
                                 (code, 6, len(d), GlyphKind.EDITED))

    def test_ordinary(self):
        d = bytearray(98)
        d[57] = 65
        self.assertEqual(read_glyph(d, 0, 98).kind, GlyphKind.ORDINARY)
        self.assertEqual(read_glyph(d, 0, 98).code, 65)

    def test_unknown_options(self):
        d = record(25, 44, 0x040d)
        self.assertIsNone(read_glyph(d, 0, len(d)))

    def test_invalid_span(self):
        d = record(25, 44)
        with self.assertRaises(ValueError):
            read_glyph(d[:-1], 0, len(d))


if __name__ == "__main__":
    unittest.main()
