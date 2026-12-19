"""Synthetic tests; run from repository root with unittest discovery."""
import unittest
from research.tb2_format.probe_real48 import real48, inspect


class Real48Tests(unittest.TestCase):
    def test_known_values(self):
        for raw, expected in [("000000000000", 0), ("810000000000", 1),
                              ("810000000080", -1), ("820000000000", 2),
                              ("800000000060", .875), ("800000000020", .625)]:
            self.assertEqual(real48(bytes.fromhex(raw)), expected)

    def test_length(self):
        with self.assertRaises(ValueError):
            real48(b"")

    def test_run(self):
        record = b"A" + bytes.fromhex("800000000060810000000000") + bytes(93)
        runs = list(inspect(record * 3))
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["length"], 3)
        self.assertEqual(runs[0]["fields"]["1"]["values"], [.875]*3)
        self.assertEqual(runs[0]["fields"]["7"]["values"], [1]*3)
        self.assertEqual(list(inspect(record * 2)), [])


if __name__ == "__main__":
    unittest.main()
