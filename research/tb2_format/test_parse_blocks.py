import unittest
import struct
from parse_blocks import walk

class BlockTests(unittest.TestCase):
    def test_regular(self):
        data=bytearray(212)
        for start,code in ((0,65),(106,66)):
            data[start:start+6]=bytes.fromhex("810000000000")
            data[start+18:start+24]=bytes.fromhex("810000000000")
            struct.pack_into("<I",data,start+36,0x40000d)
            struct.pack_into("<i",data,start+43,123)
            data[start+57]=code
            data[start+58:start+64]=bytes.fromhex("810000000000")
            data[start+64:start+70]=bytes.fromhex("810000000000")
        result=walk(data,0,2)
        self.assertEqual([g["offset"] for g in result],[57,163])
        self.assertEqual(result[0]["matrix"],[1,0,0,1,0,0])
        self.assertEqual(result[1]["plus_y"],123)

    def test_digi(self):
        data=bytearray(268)
        struct.pack_into("<I",data,36,0x40040f)
        struct.pack_into("<4I",data,57,1,2,3,5)
        data[82]=65
        data[219]=66
        result=walk(data,0,2)
        self.assertEqual([g["offset"] for g in result],[82,219])
        self.assertEqual(result[0]["points"],1)
        self.assertEqual(result[1]["start"],162)
