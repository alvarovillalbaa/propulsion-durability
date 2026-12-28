from fractions import Fraction as Q
import unittest

from span import bound, clipped
from audit_span import FrontIntegral


class ShiftSpanTests(unittest.TestCase):
    def test_center_cell_uses_clipped_union(self):
        self.assertEqual(clipped(Q(3), Q(4), Q(2), Q(5)), (1, 5))
        self.assertEqual(clipped(Q(-5), Q(5), Q(0), Q(5)), (-5, 5))

    def test_search_does_not_skip_boundary_or_interior_minima(self):
        for optimum in (Q(-1), Q(3, 8)):
            with self.subTest(optimum=optimum):
                def evaluate(left, right, *, witness):
                    if witness:
                        return {"rate": abs(left - optimum)}
                    target = min(right, max(left, optimum))
                    return {"lower": abs(target - optimum), "center_domain_mm": [left, right]}
                result = bound(Q(1), Q(1, 64), 32, evaluate, Q(0))
                self.assertTrue(result["within_tolerance"])
                self.assertEqual(result["lower"], 0)
                self.assertLessEqual(result["upper"], Q(1, 64))
                self.assertEqual(result["cover"][0]["center_domain_mm"][0], -1)
                self.assertEqual(result["cover"][-1]["center_domain_mm"][-1], 1)

    def test_capped_search_keeps_full_cover(self):
        def evaluate(left, right, *, witness):
            if witness:
                return {"rate": Q(3)}
            return {"lower": Q(1), "center_domain_mm": [left, right]}
        result = bound(Q(5), Q(1, 4), 2, evaluate, Q(2))
        self.assertEqual((result["lower"], result["upper"]), (2, 3))
        self.assertFalse(result["within_tolerance"])
        self.assertEqual(len(result["cover"]), 3)

    def test_independent_integration_cancels_affine_front(self):
        f = FrontIntegral((Q(-5), Q(5)), (Q(-7), Q(13)), (Q(-2), Q(-1), Q(1), Q(2)), Q(3))
        self.assertEqual(f.domain_values(Q(-13, 9), Q(17, 11)), (0, 0))
