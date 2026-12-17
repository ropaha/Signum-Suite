import struct
import unittest
from reader_0854 import read_glyph
from document_model import GlyphKind, ParseStatus
from document_parser import parse_document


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

    def test_family_dispatch(self):
        for version in (0x0820, 0x0830, 0x0850, 0x0851, 0x0853, 0x0854):
            with self.subTest(version=version):
                d = struct.pack("<HH", version, 0xabcd) + bytes(541)
                doc = parse_document(d)
                self.assertEqual(doc.format_id, f"ABCD{version:04X}")
                self.assertEqual(doc.status, ParseStatus.COMPLETE)
                self.assertEqual(doc.text_end, len(d))
                self.assertEqual(doc.stored_count, 0)
                self.assertEqual(parse_document(d[:4]).status, ParseStatus.INCOMPLETE)

    def test_early_object_and_line(self):
        for version in (0x0820, 0x0830):
            with self.subTest(version=version):
                header = bytearray(545)
                struct.pack_into("<HH", header, 0, version, 0xabcd)
                header[543:545] = bytes((1, 1))
                obj = bytearray(339)
                struct.pack_into("<II", obj, 36, 0x0f, 1)
                obj[57:63] = b"\x05A.ORN"
                line = bytearray(287)
                line[:4] = b"\x03EVA"
                line[285:287] = bytes((1, 1))
                glyph = bytearray(98)
                glyph[57] = 65
                glyph[58] = glyph[64] = 129
                raw = bytes(header + obj + line + glyph)
                doc = parse_document(raw)
                self.assertEqual(doc.status, ParseStatus.COMPLETE)
                self.assertEqual(doc.text_end, len(raw))
                self.assertEqual(doc.lines[0].font, "EVA")
                self.assertEqual(doc.lines[0].original_codes, b"A")
                self.assertEqual(doc.glyphs[0].offset, 545+339+287)
                self.assertEqual(parse_document(raw[:-1]).status, ParseStatus.INCOMPLETE)

    def test_short_header_formats(self):
        for version, line_size, glyph_size in ((0x0350, 49, 80), (0x0500, 287, 80), (0x0725, 287, 587)):
            with self.subTest(version=version):
                header = bytearray(36)
                struct.pack_into("<HH", header, 0, version, 0xabcd)
                struct.pack_into("<H", header, 32, 1)
                header[34] = 1
                line = bytearray(line_size)
                line[:4] = bytes((3,)) + b"EVA"
                line[-2:] = bytes((1, 1))
                glyph = bytearray(glyph_size)
                glyph[57] = 0x81
                glyph[58] = glyph[64] = 129
                raw = bytes(header + line + glyph)
                doc = parse_document(raw)
                self.assertEqual(doc.status, ParseStatus.COMPLETE)
                self.assertEqual(doc.expected_glyphs, 1)
                self.assertEqual(doc.stored_count, 1)
                self.assertEqual(doc.lines[0].original_codes, bytes((0x81,)))
                self.assertEqual(doc.glyphs[0].size, glyph_size)
                self.assertEqual(doc.text_end, len(raw))
                self.assertFalse(doc.diagnostics)
                header[32] = 2
                doc = parse_document(bytes(header + line + glyph))
                self.assertEqual(doc.status, ParseStatus.COMPLETE)
                self.assertEqual(doc.expected_glyphs, 2)
                self.assertEqual(doc.diagnostics[0].code, "glyph_count_mismatch")
                self.assertEqual(parse_document(raw[:-1]).status, ParseStatus.INCOMPLETE)
                self.assertEqual(parse_document(raw+b"x").status, ParseStatus.INVALID)
                self.assertEqual(parse_document(raw[:4]).status, ParseStatus.INCOMPLETE)

    def test_ordinary(self):
        d = bytearray(98)
        d[57] = 65
        self.assertEqual(read_glyph(d, 0, 98).kind, GlyphKind.ORDINARY)
        self.assertEqual(read_glyph(d, 0, 98).code, 65)

    def test_balken(self):
        for n, code in ((190, 84), (3275, 75), (1085, 83)):
            with self.subTest(n=n):
                d = record(n, code, 0x040d)
                g = read_glyph(b"prefix"+d, 6, len(d))
                self.assertEqual((g.code, g.offset, g.size, g.kind, g.options),
                                 (code, 6, len(d), GlyphKind.BALKEN, 0x040d))

    def test_unknown_options(self):
        d = record(25, 44, 0x040e)
        self.assertIsNone(read_glyph(d, 0, len(d)))

    def test_invalid_span(self):
        for options in (0x040f, 0x040d):
            with self.subTest(options=options):
                d = record(25, 44, options)
                with self.assertRaises(ValueError):
                    read_glyph(d[:-1], 0, len(d))
                for n in (0, 26):
                    d = record(n, 44, options)
                    with self.assertRaises(ValueError):
                        read_glyph(d, 0, len(d))


if __name__ == "__main__":
    unittest.main()
