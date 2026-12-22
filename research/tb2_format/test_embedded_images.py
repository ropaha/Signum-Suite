import unittest
import struct
from parse_mixed_objects import variable

class EmbeddedImageTests(unittest.TestCase):
    def test_images(self):
        for ext,raw in [(b"JPG",b"\xff\xd8\xff\xd9"),(b"BMP",b"BM"+struct.pack("<I",54)+bytes(48))]:
            q=102
            d=bytearray(q+1060+len(raw)+544)
            struct.pack_into("<II",d,36,0x0040040d,4)
            struct.pack_into("<I",d,69,25)
            d[q:q+9]=b"\x08IMAGEBMP"
            struct.pack_into("<I",d,q+800,len(raw))
            d[q+804:q+809]=b"\x04."+ext
            d[q+1060:q+1060+len(raw)]=raw
            d[-28:-20]=b"\xff"*4+b"\x78\x00\x00\x00"
            obj=variable(d,0,len(d))
            self.assertEqual(obj["end"],len(d))
            self.assertEqual(obj["image_size"],len(raw))
            self.assertIsNone(variable(d,0,len(d)-1))

if __name__=="__main__":
    unittest.main()
