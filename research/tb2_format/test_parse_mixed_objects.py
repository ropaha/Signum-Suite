import struct,unittest
from parse_mixed_objects import variable

class MixedTests(unittest.TestCase):
    def test_embedded(self):
        for name,options,n in [(b"MITTELPUNKT",0x0040042e,10),(b"257/KASTEN 3.0",0x0040040d,3520)]:
            q=77+n
            d=bytearray(q+832)
            struct.pack_into("<II",d,36,options,2)
            struct.pack_into("<I",d,69,n)
            d[q:q+1+len(name)]=bytes([len(name)])+name
            d[q+804:q+812]=b"\xff"*4+b"\x78\x00\x00\x00"
            obj=variable(d,0,len(d))
            self.assertTrue(obj["embedded"])
            self.assertEqual(obj["end"],len(d))
            self.assertNotIn("path",obj)
            self.assertIsNone(variable(d,0,len(d)-1))

    def test_sockel(self):
        d=bytearray(895)
        struct.pack_into("<II",d,36,13,12)
        d[57:69]=b"\x0bSOCKEL V1.0"
        struct.pack_into("<3H",d,889,1000,150,200)
        self.assertEqual(variable(d,0,len(d))["dimensions"],(1000,150,200))
        self.assertIsNone(variable(d,0,894))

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
