import unittest
from diagnose_objects import key
class DiagnosticTests(unittest.TestCase):
    def test_relative(self):
        self.assertEqual(key(r"C:\Stein\SignumNext\BAU\H.ORN"),"bau/h.orn")
        self.assertEqual(key(r"\STEIN\SIGNUMNEXT\ORN\ROSEN\A.ORN"),"orn/rosen/a.orn")
        self.assertIsNone(key("A.ORN"))
