import struct
import unittest
from parse_objects import read_object
from parse_mixed_objects import variable,jpeg_trailer_size

class V12Tests(unittest.TestCase):
    def test_bau(self):
        d=bytearray(889)
        struct.pack_into("<II",d,36,15,3)
        name=b"BAU\\TEST.BAU"
        d[57]=len(name)
        d[58:58+len(name)]=name
        self.assertEqual(read_object(d,0)["kind"],3)

    def test_mittelpunkt(self):
        q=87
        d=bytearray(q+832)
        struct.pack_into("<II",d,36,0x0000042f,2)
        struct.pack_into("<I",d,69,10)
        d[q:q+12]=b"\x0bMITTELPUNKT"
        d[q+804:q+812]=b"\xff"*4+b"\x78"+bytes(3)
        self.assertEqual(variable(d,0,len(d))["end"],len(d))

    def test_sef(self):
        jpeg=b"\xff\xd8\xff\xff\xd9"
        sef=bytes.fromhex("0000010a0e000000496d6167655f5554435f44617461313639363931393139353434330000a10a080000004d43435f44617461323632534546486a000000020000000000010a36000000230000000000a10a13000000130000002400000053454654")
        d=jpeg+sef
        self.assertEqual(jpeg_trailer_size(d,0,len(d)),98)
        self.assertEqual(jpeg_trailer_size(jpeg,0,len(jpeg)),0)
        self.assertIsNone(jpeg_trailer_size(d[:-1],0,len(d)-1))
