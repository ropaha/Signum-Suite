import unittest
from diagnose_groups import classify_y,anchor

class DiagnosticTests(unittest.TestCase):
    def test_y(self):
        for ys,kind in [([5,5],"equal"),([6,6],"uniform_offset"),([5,6],"partial_offset"),([6,7],"varying_offset")]:
            self.assertEqual(classify_y(dict(vy=5,count=2,glyphs=[dict(vy=y) for y in ys]))[0],kind)
    def test_bounds(self):
        self.assertEqual(anchor(b"",0)["reason"],"bounds")
