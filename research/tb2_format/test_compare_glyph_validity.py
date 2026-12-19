import unittest
from compare_glyph_validity import summarize, outcome


class ValidityComparisonTests(unittest.TestCase):
    def test_states(self):
        result = summarize([("F", b"AaZ\xfa"), ("X", b"B")],
                           "ABCD1114", {"f": [frozenset(b"A")]}, set())
        self.assertEqual(result[0], dict(direct=1, fallback=1, missing=1, space=1, unknown=1))

    def test_ancient_space(self):
        self.assertEqual(summarize([("F", b" ")], "FA408904", {}, set())[0], {"space": 1})
        self.assertEqual(summarize([("F", b" ")], "ABCD1114", {}, set())[0], {"unknown": 1})

    def test_outcomes(self):
        a = ({"direct": 1}, {}, {})
        b = ({"direct": 2}, {}, {})
        c = ({"direct": 1, "unknown": 1}, {}, {})
        self.assertEqual(outcome(a, a), "equal")
        self.assertEqual(outcome(a, b), "more_valid")
        self.assertEqual(outcome(b, a), "fewer_valid")
        self.assertEqual(outcome(a, c), "same_valid_different_details")

    def test_ambiguous_font(self):
        result = summarize([("F", b"A")], "ABCD1114",
                           {"f": [frozenset(b"A"), frozenset(b"B")]}, set())
        self.assertEqual(result[0], {"unknown": 1})


if __name__ == "__main__":
    unittest.main()
