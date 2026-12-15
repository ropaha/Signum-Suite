import unittest
from profile_matrices import classify, translation_bucket

class ToleranceTests(unittest.TestCase):
    def test_noise(self):
        self.assertEqual(classify([1,0,0,1,0,1e-7])[0],"identity")
        self.assertEqual(classify([1,0,0,1,0,.001])[0],"identity")
        self.assertEqual(classify([1,0,0,1,0,.00101])[0],"translation_only")
    def test_rotation_noise(self):
        self.assertEqual(classify([0,1.00000003,-1.00000003,0,2,3])[0],"rotation")
    def test_buckets(self):
        self.assertEqual(translation_bucket(0),"<= 0")
        self.assertEqual(translation_bucket(.001),"<= 0.001")
        self.assertEqual(translation_bucket(10001),"> 10000")
