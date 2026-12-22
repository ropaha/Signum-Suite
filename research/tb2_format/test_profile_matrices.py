import unittest
from profile_matrices import classify

class MatrixTests(unittest.TestCase):
    def test_categories(self):
        for matrix,kind in [
            ([1,0,0,1,0,0],"identity"),
            ([1,0,0,1,2,3],"translation_only"),
            ([0,1,-1,0,0,0],"rotation"),
            ([2,0,0,3,0,0],"axis_scale"),
            ([0,2,-3,0,0,0],"rotation_and_scale"),
            ([-1,0,0,1,0,0],"reflection_or_reflected_scale"),
            ([1,1,0,1,0,0],"nonorthogonal"),
            ([1,0,0,0,0,0],"singular_or_near_singular")]:
            with self.subTest(kind=kind):
                self.assertEqual(classify(matrix)[0],kind)
    def test_translation_independent(self):
        self.assertTrue(classify([0,1,-1,0,2,3])[1])
    def test_tolerance(self):
        self.assertEqual(classify([1+1e-10,0,0,1,0,0])[0],"identity")
