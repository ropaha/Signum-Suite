import unittest
from parse_lines import parse_lines, real48

class StructureTests(unittest.TestCase):
    def test_real48(self):
        self.assertEqual(real48(bytes.fromhex("820000000010")), 2.25)
        self.assertEqual(real48(bytes.fromhex("800000000060")), .875)

    def test_transformed_glyph_and_short_tail(self):
        b = bytearray(5+343+106+13)
        b[:4] = bytes.fromhex("1411cdab")
        b[4] = 4
        b[5:9] = b"EVA2"
        b[5+257] = 40
        b[5+261] = 100
        b[5+284:5+286] = bytes([1,2])
        p = 5+343
        b[p:p+13] = bytes.fromhex("41820000000010810000000000")
        b[p+106:p+119] = bytes.fromhex("42820000000010819ee9d9785e")
        lines = parse_lines(bytes(b))
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["preview"], "AB")
        self.assertGreater(lines[0]["glyphs"][1]["scale_y"], 1)
        self.assertEqual(parse_lines(bytes(b[:-1])), [])
        self.assertEqual(parse_lines(b"wrong"), [])

    def test_length_byte_and_dirty_padding(self):
        for name in (b"BRONZE\\STRASSACKER\\SCHWERE BLOCK", b"PR\xc4GNANT", b"EVA2"):
            with self.subTest(name=name):
                b = bytearray(5+343+13)
                b[:4] = bytes.fromhex("1411cdab")
                b[4] = len(name)
                b[5:5+len(name)] = name
                b[5+len(name):260] = b"\xff"*(255-len(name))
                b[5+257] = 40
                b[5+261] = 100
                b[5+284:5+286] = bytes([1,1])
                b[348:361] = bytes.fromhex("41820000000010810000000000")
                self.assertEqual(parse_lines(bytes(b))[0]["font"],name.decode("latin-1"))
                b[348] = 0
                self.assertEqual(parse_lines(bytes(b)), [])

    def test_geometry_filter(self):
        b = bytearray(361)
        b[:4] = bytes.fromhex("1411cdab")
        b[4:9] = b"\x04EVA2"
        b[262] = 40
        b[266] = 100
        b[289:291] = bytes([1,1])
        b[348:361] = bytes.fromhex("41ff0000000000810000000000")
        self.assertEqual(len(parse_lines(bytes(b), geometry=False)), 1)
        self.assertEqual(parse_lines(bytes(b)), [])

    def test_digi_record(self):
        b = bytearray(348+106+25+137+13)
        b[:4] = bytes.fromhex("1411cdab")
        b[4:9] = b"\x04EVA2"
        b[262] = 40
        b[266] = 100
        b[289:291] = bytes([1,3])
        glyph = bytes.fromhex("41810000000000810000000000")
        b[348:361] = glyph
        p = 454
        b[p-21:p-19] = b"\x0f\x04"
        b[p+12:p+16] = (5).to_bytes(4,"little")
        b[p+25:p+38] = b"B"+glyph[1:]
        b[p+162:p+175] = b"C"+glyph[1:]
        self.assertEqual(parse_lines(bytes(b))[0]["preview"], "ABC")
        self.assertTrue(parse_lines(bytes(b))[0]["glyphs"][1]["edited"])
        b[p+12] = 6
        self.assertEqual(parse_lines(bytes(b)), [])

if __name__ == "__main__":
    unittest.main()
