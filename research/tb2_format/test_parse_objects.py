import unittest,struct
from unittest.mock import patch
from parse_objects import read_object,read_objects
def obj(name,kind):
    b=bytearray(889)
    struct.pack_into("<II",b,36,0x0040000f,kind)
    n=name.encode("latin-1")
    b[57]=len(n)
    b[58:58+len(n)]=n
    return bytes(b)
class ObjectTests(unittest.TestCase):
    def test_records(self):
        d=b"\x02"+obj("ORN\\rose.ORN",2)+obj("STN\\a.STN",1)+b"\x01\x00\x00\x00"
        with patch("parse_objects.discover",return_value=[{"start":len(d)}]):
            self.assertEqual([x["kind"] for x in read_objects(d)],[2,1])
            self.assertIsNone(read_objects(b"\x03"+d[1:]))
        self.assertIsNone(read_object(d, len(d)-10))
