from fractions import Fraction as Q
import unittest

from audit_bridge import independent_inverse
from transfer import displacement_allowance, equivalent_drive, near_drive


class BridgeTests(unittest.TestCase):
    def test_inverse_keeps_gaps_and_closed_singletons(self):
        xs = [Q(1), Q(2), Q(5), Q(6)]
        curves = {"one": dict(zip(xs, map(Q, (1, 2, 4, 2)))),
                  "two": dict(zip(xs, map(Q, (1, 2, 3, 2))))}
        observed = equivalent_drive(Q(2), curves, xs, Q(1))
        self.assertEqual(observed, [[2, 2], [6, 6]])
        self.assertEqual(observed, independent_inverse(Q(2), list(curves.values()), xs, Q(1)))

    def test_crossing_produces_interval(self):
        xs = [Q(0), Q(2)]
        curves = {"rises": {0: Q(0), 2: Q(4)}, "falls": {0: Q(2), 2: Q(0)}}
        match = equivalent_drive(Q(1), curves, xs, Q(2))
        self.assertEqual(match, [[0, Q(1, 2)], [1, 2]])
        self.assertEqual(match, independent_inverse(Q(1), list(curves.values()), xs, Q(2)))

    def test_query_refuses_one_sided_support(self):
        partial = near_drive({"a": [(Q(2), Q(1)), (Q(4), Q(2))], "b": [(Q(2), Q(3))]}, Q(3), Q(2), 1)
        self.assertFalse(partial["coupons"]["b"]["eligible"])
        self.assertIsNone(partial["rate_range_mm_per_cycle"])

    def test_endpoint_error_allows_two_antialigned_adjustments(self):
        self.assertEqual(displacement_allowance(Q(3), 2, (Q(3), Q(4)))["minimum_endpoint_halfwidth_mm"], Q(3, 2))
