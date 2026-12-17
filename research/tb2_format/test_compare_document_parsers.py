import unittest
from compare_document_parsers import compare_lines


class ComparisonTests(unittest.TestCase):
    def test_equal(self):
        self.assertEqual(compare_lines([], []), "equal")
        self.assertEqual(compare_lines([("F", b"A")], [("F", b"A")]), "equal")

    def test_font_only(self):
        self.assertEqual(compare_lines([("F", b"A")], [("G", b"A")]), "font_only")

    def test_boundaries(self):
        self.assertEqual(compare_lines([("F", b"AB")], [("F", b"A"), ("F", b"B")]), "line_boundaries")

    def test_text(self):
        self.assertEqual(compare_lines([("F", b"AB")], [("F", b"BA")]), "text_difference")

    def test_empty(self):
        self.assertEqual(compare_lines([], [("F", b"A")]), "pattern_empty")
        self.assertEqual(compare_lines([("F", b"A")], []), "structure_empty")


if __name__ == "__main__":
    unittest.main()
