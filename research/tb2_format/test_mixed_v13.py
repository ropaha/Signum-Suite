import struct
import unittest
from parse_mixed_objects import variable,jpeg_trailer_size

class V13Tests(unittest.TestCase):
    def test_stn(self):
        q=77+485
        d=bytearray(q+832)
        struct.pack_into("<II",d,36,0x0040040f,1)
        struct.pack_into("<I",d,69,485)
        name=b"TEMP.STN"
        d[q]=len(name)
        d[q+1:q+1+len(name)]=name
        d[q+804:q+812]=b"\xff"*4+b"\x78"+bytes(3)
        self.assertEqual(variable(d,0,len(d))["end"],len(d))
        self.assertIsNone(variable(d,0,len(d)-1))

    def test_debug(self):
        jpeg=b"\xff\xd8\xff\xff\xd9"
        trailer=b"aecDebug"+bytes(1024)+b"atmDebug"+bytes(10)+b"afDebug"+bytes(10)+b"awbDebug"+bytes(10)
        d=jpeg+trailer
        self.assertEqual(jpeg_trailer_size(d,0,len(d)),len(trailer))
        bad=d.replace(b"afDebug",b"unknown")
        self.assertIsNone(jpeg_trailer_size(bad,0,len(bad)))
