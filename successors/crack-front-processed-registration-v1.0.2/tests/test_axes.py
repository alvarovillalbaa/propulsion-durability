from fractions import Fraction as Q
import unittest

from run_axes import orientations, table_range
from audit_axes import check_axes


class AxisTests(unittest.TestCase):
    def test_both_signs_and_row_orders(self):
        red = [[20, 20], [22, 22], [26, 26]]
        ext = [Q(5), Q(7), Q(8)]
        checks = orientations(red, ext, Q(1, 2))
        self.assertEqual(check_axes(red, ext, Q(1, 2), checks, Q(1, 100)), ["reverse_negative"])
        self.assertEqual(checks["reverse_negative"]["median_origin_mm"], 18)

    def test_shift_uses_bottom_origin_and_both_row_spacings(self):
        self.assertEqual(table_range([[0, 2]], [2, 4], 11, Q(1), Q(2)), [2, 4])
        self.assertIsNone(table_range([], [2, 4], 11, Q(1), Q(2)))
