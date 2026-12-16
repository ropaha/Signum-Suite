import struct
import unittest
from parse_mixed_objects import variable


class V15Tests(unittest.TestCase):
    def test_mittelpunkt_options(self):
        q = 87
        for options in (0x0040042e, 0x0000042f, 0x0040042f, 0x00400430):
            with self.subTest(options=hex(options)):
                d = bytearray(q+832)
                struct.pack_into("<II", d, 36, options, 2)
                struct.pack_into("<I", d, 69, 10)
                name = b"MITTELPUNKT"
                d[q] = len(name)
                d[q+1:q+1+len(name)] = name
                d[q+804:q+812] = b"\xff"*4+b"\x78"+bytes(3)
                obj = variable(d, 0, len(d))
                if options == 0x00400430:
                    self.assertIsNone(obj)
                else:
                    self.assertEqual(obj["name"], "MITTELPUNKT")
                    self.assertEqual(obj["end"], 919)
                    self.assertEqual(obj["contours"], 2)
                    self.assertIsNone(variable(d, 0, len(d)-1))
