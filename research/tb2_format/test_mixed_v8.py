import struct,unittest
from parse_mixed_objects import variable
class V8Tests(unittest.TestCase):
    def test_mislabeled_bmp(self):
        q=102
        image=q+1060
        d=bytearray(image+54+544)
        struct.pack_into("<II",d,36,0x00420409,1)
        struct.pack_into("<I",d,69,25)
        d[q:q+9]=b"\x08IMAGESTN"
        struct.pack_into("<I",d,q+800,54)
        d[q+804:q+809]=b"\x04.JPG"
        d[image:image+2]=b"BM"
        struct.pack_into("<I",d,image+2,54)
        d[-28:-20]=b"\xff"*4+b"\x78"+bytes(3)
        o=variable(d,0,len(d))
        self.assertEqual((o["image_format"],o["declared_image_format"]),("BMP","JPG"))
        d[image]=0
        self.assertIsNone(variable(d,0,len(d)))
    def test_legacy_orn(self):
        q=77+35
        d=bytearray(q+847)
        struct.pack_into("<II",d,36,0x0000040f,2)
        struct.pack_into("<I",d,69,35)
        name=b"F:\\test.ORN"
        d[q]=len(name)
        d[q+1:q+1+len(name)]=name
        d[-28:-20]=b"\xff"*4+b"\x78"+bytes(3)
        self.assertEqual(variable(d,0,len(d))["end"],len(d))
