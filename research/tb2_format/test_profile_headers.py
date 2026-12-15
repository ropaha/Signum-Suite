import unittest
from profile_headers import header,values

class HeaderTests(unittest.TestCase):
    def test_offsets(self):
        raw=bytearray(287)
        raw[0]=4
        raw[1:5]=b"EVA2"
        raw[256:264]=bytes.fromhex("19002800ed006400")
        raw[264]=40
        raw[285:287]=bytes([1,8])
        self.assertEqual(header(b"abc"+raw,{"offset":4}),raw)
        v=values(raw)
        self.assertEqual((v["gap"],v["height"],v["length"],v["width_percent"],v["spacing_percent"],v["count"]),(25,40,237,100,40,8))
