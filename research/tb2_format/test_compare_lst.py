import unittest
from compare_lst import read_lst, compare

class LstTests(unittest.TestCase):
    def test_split_plus(self):
        row = "|+|\n|T| 9567|17500|7166|1.00|1.00|0|0|0|0|0|0|0|0|0|0|74|0|0000|1101|"
        raw = (" Signum Standard\\EVA14 40 100 + 40 25 10\nZEILE: 1\n"+row).encode("cp1252")
        result = read_lst(raw)
        self.assertEqual(result[0][1][0]["code"],43)
        self.assertFalse(result[0][1][0]["edited"])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            read_lst(b"not a listing")
        with self.assertRaises(ValueError):
            compare(b"",[])
