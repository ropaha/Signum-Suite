import unittest
from compare_lst import read_lst

class ExtendedLstTests(unittest.TestCase):
    def test_matrix_and_options(self):
        row = "|A|A|T|100|200|30|1.00|1.00|0|0|0|0|0|0|0|0|0|0|4|0|0000|00000000010000000000000000001101|0 30 100 200|1.00 [1,1]; 0.00 [1,2]; 0.00 [2,1]; 1.00 [2,2]; |"
        raw = (" Signum Standard\\EVA2 40 100 A 40 25 10\nZEILE: 1\n"+row).encode("cp1252")
        glyph = read_lst(raw)[0][1][0]
        self.assertEqual(glyph["goptions"],0x40000d)
        self.assertEqual(glyph["matrix"]["2,2"],1.0)
