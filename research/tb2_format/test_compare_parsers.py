import unittest
from compare_parsers import classify

class ComparisonTests(unittest.TestCase):
    def test_categories(self):
        for a,b,want in [(b"",b"","no_text"),(b"AB",b"AB","identical"),
                         (b"AB",b"ACB","more"),(b"ACB",b"AB","less"),
                         (b"AB",b"AC","different"),(b"AB",b"XYZ","different"),
                         (b"A",b"","less"),(b"",b"A","more")]:
            with self.subTest(a=a,b=b):
                self.assertEqual(classify(a,b),want)

if __name__ == "__main__":
    unittest.main()
