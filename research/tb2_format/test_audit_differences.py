import unittest
from audit_differences import audit

def line(text):
    return {"glyphs":[{"code":c} for c in text]}

class AuditTests(unittest.TestCase):
    def test_insert(self):
        group, extra, missing = audit([("A",b"AB")],[line(b"AB"),line(b"CD")])
        self.assertEqual((group,len(extra),len(missing)),("more",1,0))
    def test_new(self):
        self.assertEqual(audit([], [line(b"A")])[0],"new_text")
    def test_replace(self):
        group, extra, missing = audit([("A",b"AB")],[line(b"AC")])
        self.assertEqual((group,len(extra),len(missing)),("different",1,1))
