from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_smooth import Primitive, allowance, divided_weights, smooth_trial, subdivide
from audit_smooth import CumulativeMoments, verified_trial


class SmoothTests(unittest.TestCase):
    def test_quadratic_cancellation_and_per_frame_cubic_scale(self):
        xs = list(map(Q, (0, 1, 2, 3)))
        terms = list(zip(xs, divided_weights(xs), strict=True))
        self.assertEqual([sum(w*x**n for x, w in terms) for n in range(3)], [0, 0, 0])
        self.assertEqual(allowance(terms), Q(1, 2))

    def test_two_box_smoothing_of_absolute_value(self):
        x, y = list(map(Q, (-2, 0, 2))), list(map(Q, (2, 0, 2)))
        result = smooth_trial(Primitive(x, y), Q(1, 2), 3, Q(1, 3))
        self.assertEqual(result["per_frame_third_derivative_per_mm2"], Q(1))
        self.assertEqual(result["residual_range_enclosure_mm"], [Q(-1, 3), Q(0)])
        self.assertEqual(result["status"], "attained")
        independent = verified_trial(CumulativeMoments(x, y), Q(1, 2), 3, Q(1, 3))
        self.assertEqual(independent, (Q(1), Q(-1, 3), Q(0), Q(1, 3), 4, 0, "attained"))

    def test_bernstein_subdivision_tightens_interior_bounds(self):
        control = tuple(map(Q, (0, 2, 2, 0)))
        self.assertEqual(subdivide(control, 0), (0, 2))
        self.assertEqual(subdivide(control, 1), (0, Q(3, 2)))
