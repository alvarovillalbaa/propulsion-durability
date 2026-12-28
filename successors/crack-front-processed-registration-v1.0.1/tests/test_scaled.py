from fractions import Fraction as Q
import unittest

from audit_scaled import check_scaled
from run_scaled import scaled_support


class ScaleTests(unittest.TestCase):
    def test_zero_raster_shift_has_nonzero_coordinate_change(self):
        self.assertEqual(scaled_support([[0, 0]], [1, 2], Q(1), Q(2)), [1, 2])

    def test_exact_extrema_resolve_across_samples_and_shifts(self):
        shifts = [[0, -1], [0, 2]]
        plan = {"sample_radius_px": 2, "sample_step_px": 1}
        result = scaled_support(shifts, list(range(3, 8)), Q(2), Q(1))
        self.assertEqual(result, [-8, -1])
        check_scaled(plan, {"retained_xy_px": shifts, "transverse_support_mm": result}, 5, 0, Q(2), Q(1))

    def test_empty_search_stays_unresolved(self):
        self.assertIsNone(scaled_support([], [1, 2], Q(1), Q(2)))
        with self.assertRaisesRegex(ValueError, "literal frame-dependent"):
            check_scaled({"sample_radius_px": 0, "sample_step_px": 1},
                         {"retained_xy_px": [], "transverse_support_mm": [0, 0]}, 1, 0, Q(1), Q(2))
