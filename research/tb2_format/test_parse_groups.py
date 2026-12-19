import struct
import unittest
from parse_groups import read_group

class GroupTests(unittest.TestCase):
    def test_two_lines(self):
        h=bytearray(287)
        h[:5]=b"\x04EVA2"
        struct.pack_into("<h3H",h,256,-25,40,100,100)
        struct.pack_into("<i",h,281,-6500)
        h[285:287]=b"\x01\x01"
        g=bytearray(106)
        g[57]=65
        g[58]=g[64]=129
        struct.pack_into("<i",g,74,-6500)
        m=struct.pack("<16dB",1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1,2)
        data=m+bytes(h+g)*2
        group=read_group(data,0)
        self.assertEqual(group["end"],len(data))
        self.assertEqual(len(group["lines"]),2)
        self.assertEqual(group["lines"][1]["gap"],-25)
        self.assertEqual(group["lines"][1]["vy"],-6500)
        self.assertIsNone(read_group(data[:-1],0))
