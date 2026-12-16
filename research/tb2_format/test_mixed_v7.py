import unittest,struct
from parse_mixed_objects import variable,tail_value,preview_boundary
class V7Tests(unittest.TestCase):
    def test_tail(self):
        d=bytes(4)+b"\xff"*4+b"\x78"+bytes(3)+struct.pack("<d",-180)+bytes(12)
        self.assertEqual(tail_value(d,len(d)),-180)
        self.assertIsNone(tail_value(d[:-1],31))
    def test_orn(self):
        for extra in (0,15):
            q=112
            d=bytearray(q+832+extra)
            struct.pack_into("<II",d,36,0x0040040f,2)
            struct.pack_into("<I",d,69,35)
            name=b"C:\\test.ORN"
            d[q]=len(name)
            d[q+1:q+1+len(name)]=name
            d[-32:]=bytes(4)+b"\xff"*4+b"\x78"+bytes(3)+struct.pack("<d",9.0)+bytes(12)
            self.assertEqual(variable(d,0,len(d))["end"],len(d))
    def test_preview(self):
        bmp=bytearray(54)
        bmp[:2]=b"BM"
        struct.pack_into("<I",bmp,2,54)
        struct.pack_into("<I",bmp,14,40)
        d=b"abc"+bytes(8)+b"\x01"+bmp+bytes(196)
        self.assertEqual(preview_boundary(d),3)
        self.assertIsNone(preview_boundary(d[:-1]))
