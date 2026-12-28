from fractions import Fraction as Q
import unittest

from audit import verify_bounds
from envelope import Metric, bounds, radius, slope_profile
from types import SimpleNamespace


class PeakTests(unittest.TestCase):
    def test_metric_spacing_attains_constant_reading_bound(self):
        m = Metric.make((Q(0), Q(3), Q(6)), (Q(1), Q(3)))
        x = m.optimal_sites()
        self.assertEqual(x, (Q(2), Q(4), Q(16, 3)))
        s = tuple(m.to_metric(q) for q in x)
        self.assertEqual(radius(s, Q(12)), Q(2))
        row = bounds(s, [Q(10)] * 3, Q(12), Q(1, 4))
        self.assertEqual(row["width_mm"], Q(5, 2))
        self.assertEqual(verify_bounds(s, [Q(10)] * 3, Q(12), Q(1, 4), row), 8)

    def test_cones_tighten_nominal_high_point(self):
        s, y = (Q(1), Q(2), Q(8)), [Q(0), Q(2), Q(3)]
        allowed = bounds(s, y, Q(9), Q(1, 2))
        self.assertEqual(allowed["minimum_consistent_radius_mm"], Q(1, 2))
        self.assertFalse(allowed["all_perturbations_consistent"])
        self.assertEqual(allowed["lower_mm"], Q(5, 2))
        self.assertEqual(allowed["upper_mm"], Q(11, 2))
        self.assertEqual(verify_bounds(s, y, Q(9), Q(1, 2), allowed), 8)
        rejected = bounds(s, y, Q(9), Q(0))
        self.assertEqual(rejected["status"], "contradiction")
        self.assertEqual(verify_bounds(s, y, Q(9), Q(0), rejected), 0)

    def test_interval_crossing_zone_inherits_its_slope(self):
        curve = SimpleNamespace(positions=(Q(0), Q(2), Q(4)), extension=(Q(1), Q(3), Q(9)))
        self.assertEqual(slope_profile(curve, (Q(0), Q(1), Q(3), Q(4))), [Q(1), Q(3), Q(3)])

    def test_width_crosses_boundary_in_metric_exactly(self):
        m = Metric.make((Q(0), Q(2), Q(4)), (Q(1), Q(2)))
        self.assertEqual(m.to_metric(Q(2)), Q(2))
        self.assertEqual(m.to_physical(Q(2)), Q(2))
        self.assertEqual(m.to_physical(Q(6)), Q(4))
        with self.assertRaises(ValueError):
            m.to_physical(Q(7))
