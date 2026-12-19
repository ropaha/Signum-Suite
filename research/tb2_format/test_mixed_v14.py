import struct
import unittest
from parse_mixed_objects import legacy_bmp_size, jpeg_trailer_size, variable


class V14Tests(unittest.TestCase):
    def test_bmp(self):
        bmp = bytearray(62)
        struct.pack_into("<2sIHHI", bmp, 0, b"BM", 62, 0, 0, 54)
        struct.pack_into("<IiiHHII", bmp, 14, 40, 2, 1, 1, 24, 0, 8)
        self.assertEqual(legacy_bmp_size(bmp, 0, len(bmp)), 62)
        self.assertIsNone(legacy_bmp_size(bmp, 0, len(bmp)-1))
        q = 102
        d = bytearray(q+800+len(bmp)+544)
        struct.pack_into("<II", d, 36, 0x409, 1)
        struct.pack_into("<I", d, 69, 25)
        d[q:q+9] = b"\x08IMAGESTN"
        d[q+544:q+548] = b"\x03BMP"
        d[q+800:q+800+len(bmp)] = bmp
        d[-28:-20] = b"\xff"*4+b"\x78"+bytes(3)
        self.assertEqual(variable(d, 0, len(d))["end"], len(d))
        self.assertIsNone(variable(d, 0, len(d)-1))
        struct.pack_into("<I", bmp, 30, 1)
        self.assertIsNone(legacy_bmp_size(bmp, 0, len(bmp)))

    def test_motion_photo(self):
        def box(kind, payload):
            return struct.pack(">I4s", 8+len(payload), kind)+payload
        video = box(b"ftyp", b"isom"+bytes(4))+box(b"mdat", b"video")+box(b"moov", b"meta")
        jpeg = (b'\xff\xd8\xff GCamera:MotionPhoto="1" <rdf:li><Container:Item '
                b'Item:Semantic="MotionPhoto" Item:Mime="video/mp4" Item:Length="'
                + str(len(video)).encode()+b'"/></rdf:li>\xff\xd9')
        d = jpeg+video
        self.assertEqual(jpeg_trailer_size(d, 0, len(d)), len(video))
        self.assertIsNone(jpeg_trailer_size(d, 0, len(d)-1))
        bad = d.replace(b"moov", b"free")
        self.assertIsNone(jpeg_trailer_size(bad, 0, len(bad)))
        bad = d.replace(b'MotionPhoto="1"', b'MotionPhoto="0"')
        self.assertIsNone(jpeg_trailer_size(bad, 0, len(bad)))
