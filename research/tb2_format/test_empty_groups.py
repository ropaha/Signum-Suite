import unittest
from discover_groups import discover, EMPTY_SUFFIX
from parse_lines import MAGIC

class EmptyGroupTests(unittest.TestCase):
    def test_strict_empty(self):
        data=MAGIC+bytes(100)+EMPTY_SUFFIX
        groups=discover(data)
        self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]["start"],len(MAGIC)+104)
        self.assertEqual(groups[0]["end"],len(data)-5)
        self.assertEqual(groups[0]["lines"],[])
    def test_reject_truncated_or_nonmodern(self):
        self.assertEqual(discover(MAGIC+EMPTY_SUFFIX[:-1]),[])
        self.assertEqual(discover(b"other"+EMPTY_SUFFIX),[])

if __name__=="__main__":
    unittest.main()
