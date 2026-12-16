import struct
import unittest
from parse_mixed_objects import variable

class V11Tests(unittest.TestCase):
    def record(self,kind,options,name,extra):
        q=102
        d=bytearray(q+832+extra)
        struct.pack_into("<II",d,36,options,kind)
        struct.pack_into("<I",d,69,25)
        d[q]=len(name)
        d[q+1:q+1+len(name)]=name
        d[-28:-20]=b"\xff"*4+b"\x78"+bytes(3)
        return bytes(d)

    def test_kasten(self):
        for options in (0x0000040d,0x0040040d):
            for name in (b" 9/KASTEN 1.0",b"10/KASTEN 1.0"):
                d=self.record(2,options,name,0)
                self.assertEqual(variable(d,0,len(d))["end"],934)

    def test_stn(self):
        d=self.record(1,0x0000040f,b"E:\\Stein\\Signum\\STN\\EH0001.STN",15)
        o=variable(d,0,len(d))
        self.assertEqual(o["end"],949)
        self.assertTrue(o["embedded"])
        self.assertNotIn("path",o)
        self.assertIsNone(variable(d[:-1],0,len(d)-1))
