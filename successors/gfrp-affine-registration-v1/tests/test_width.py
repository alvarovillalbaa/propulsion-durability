from fractions import Fraction as Q
import unittest

from width import one_fit


class AffineWidth(unittest.TestCase):
    def test_linear_curve(self):
        fit = one_fit([(Q(0), Q(2)), (Q(1), Q(4)), (Q(3), Q(8))])
        self.assertEqual(fit, {"width_mm": 0, "slope": 2, "triangle_mm": None})

    def test_both_sides_of_a_chord(self):
        for sign in (-1, 1):
            points = [(Q(0), Q(0)), (Q(1), Q(2*sign)), (Q(3), Q(1))]
            fit = one_fit(points)
            self.assertEqual(fit["width_mm"], abs(Q(2*sign) - Q(1, 3)))
            self.assertEqual(fit["slope"], Q(1, 3))
            self.assertEqual(fit["triangle_mm"], (0, 1, 3))
