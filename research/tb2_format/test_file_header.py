import unittest
import struct
from profile_file_header import read_header
from parse_lines import MAGIC

class FileHeaderTests(unittest.TestCase):
    def test_header(self):
        d=MAGIC+struct.pack("<I",5)+b"11.48"+struct.pack("<I",14)+b"SignumNext.exe"+bytes(2)+bytes.fromhex("810000000000")*3
        h=read_header(d)
        self.assertEqual(h["end"],51)
        self.assertEqual(h["version"],"11.48")
        self.assertEqual(h["factor"],1)
        with self.assertRaises(ValueError):
            read_header(d[:-1])
