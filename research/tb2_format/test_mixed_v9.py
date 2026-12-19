import struct,unittest
from parse_mixed_objects import incomplete_image,paired_offsets
from parse_lines import MAGIC

class V9Tests(unittest.TestCase):
    def test_fragment(self):
        for size,options,count in ((646,0x00420409,1),(902,0x00000409,2)):
            p=600
            q=p+102
            d=bytearray(p+size)
            d[:len(MAGIC)]=MAGIC
            d[p-1]=count
            struct.pack_into("<II",d,p+36,options,1)
            struct.pack_into("<I",d,p+69,25)
            d[q:q+9]=b"\x08IMAGESTN"
            path=b"C:\\test.JPG"
            d[q+289:q+289+len(path)]=path
            self.assertEqual(incomplete_image(d)["offset"],p)
            d[-1]=1
            self.assertIsNone(incomplete_image(d))
    def test_duplicate_pairs(self):
        objects=[dict(kind=k,identifier="same",offset=i*10,end=(i+1)*10)
                 for i,k in enumerate((13,14,13,14))]
        self.assertEqual(paired_offsets(objects),{0,10,20,30})
        objects[2]["end"]=29
        self.assertEqual(paired_offsets(objects),set())
