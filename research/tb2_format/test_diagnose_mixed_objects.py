import unittest
import struct
from unittest.mock import patch
from diagnose_mixed_objects import inspect, empty_candidates

class DiagnosticTests(unittest.TestCase):
    def test_empty_group(self):
        d=b"prefix"+struct.pack("<I16d",1,1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)+bytes(6)
        self.assertEqual(empty_candidates(d),[dict(start=10,end=len(d)-5,count=0)])
        self.assertEqual(empty_candidates(d[:-1]),[])

    @patch("diagnose_mixed_objects.inventory",return_value=[(20,909,2)])
    @patch("diagnose_mixed_objects.discover",return_value=[])
    @patch("diagnose_mixed_objects.mixed",return_value=("no_text_groups",[]))
    def test_unanchored(self,m,g,i):
        result=inspect(bytes(1000))
        self.assertEqual(result["extra"],[dict(offset=20,end=909,kind=2)])
        self.assertEqual(result["reason"],"no_text_groups")

    @patch("diagnose_mixed_objects.inventory",return_value=[])
    @patch("diagnose_mixed_objects.discover",return_value=[{"start":100}])
    @patch("diagnose_mixed_objects.mixed",return_value=("count_match",[dict(offset=20,kind=13,identifier="x")]))
    def test_unpaired(self,m,g,i):
        self.assertEqual(inspect(bytes(100))["links"],[dict(offset=20,kind=13,text_count=1,dim_count=0)])

if __name__=="__main__":
    unittest.main()
