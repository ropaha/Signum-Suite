import struct,unittest
from parse_mixed_objects import variable

class MixedTests(unittest.TestCase):
    def test_text(self):
        d=bytearray(82+832)
        struct.pack_into("<II",d,36,0x50040d,13)
        struct.pack_into("<I",d,69,5)
        d[82:87]=b"\x04TEXT"
        d[886:894]=b"\xff"*4+b"\x78\x00\x00\x00"
        d+=struct.pack("<I",4)+b"SYS1"+struct.pack("<HI",20,1)+b"\x84"+struct.pack("<I",0)
        obj=variable(d,0,len(d))
        self.assertEqual(obj["text"],"ä")
        self.assertEqual(obj["end"],len(d))
        self.assertIsNone(variable(d,0,len(d)-1))

if __name__=="__main__":
    unittest.main()
