import struct
import unittest
from parse_blocks import walk
from parse_lines import read_glyphs

class BalkenTests(unittest.TestCase):
    def test_variable_record(self):
        for n in (155,405):
            b=bytearray(341+n+106)
            struct.pack_into("<I",b,36,0x0440040D)
            struct.pack_into("<4I",b,57,5723,18164,25539,n)
            p=57+60+n
            b[p]=67
            b[p+1]=b[p+7]=129
            q=341+n+57
            b[q]=68
            b[q+1]=b[q+7]=129
            for rows in (walk(b,0,2),read_glyphs(b,57,2)):
                self.assertEqual([g["code"] for g in rows],[67,68])
                self.assertTrue(rows[0]["balken"])
                self.assertFalse(rows[0]["edited"])
                self.assertEqual(rows[1]["offset"],q)
