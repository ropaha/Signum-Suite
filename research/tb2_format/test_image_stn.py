import unittest,struct
from discover_groups import discover,EMPTY_SUFFIX
from parse_lines import MAGIC
from parse_mixed_objects import variable

class ImageStnTests(unittest.TestCase):
    def test_external(self):
        q=102
        d=bytearray(q+1088)
        struct.pack_into("<II",d,36,4326409,1)
        struct.pack_into("<I",d,69,25)
        d[q:q+9]=b"\x08IMAGESTN"
        path=b"C:\\test.jpg"
        d[q+288]=len(path)
        d[q+289:q+289+len(path)]=path
        d[-32:]=bytes(4)+b"\xff"*4+b"\x78"+bytes(23)
        self.assertEqual(variable(d,0,len(d))["name"],"IMAGESTN")
        self.assertIsNone(variable(d,0,len(d)-1))
    def test_preview(self):
        bmp=bytearray(54)
        bmp[:2]=b"BM"
        struct.pack_into("<I",bmp,2,54)
        d=MAGIC+EMPTY_SUFFIX[:-5]+bytes(4)+b"\x01"+bmp+bytes(196)
        self.assertEqual(discover(d)[0]["count"],0)
        self.assertEqual(discover(d[:-1]),[])
