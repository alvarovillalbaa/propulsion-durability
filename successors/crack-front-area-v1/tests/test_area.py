from fractions import Fraction as Q
from unittest import TestCase

from area import area_interval, centers, sharp_width


class AreaTests(TestCase):
    def test_area_endpoints_include_tilt_shift(self):
        self.assertEqual(area_interval((Q(1),), [Q(1)], Q(2), Q(3), Q(1), Q(1), Q(0)), (Q(-2), Q(6)))

    def test_optimal_sites_and_tilted_witness(self):
        w = Q(10)
        locations = centers(w, 2)
        np = (Q(3), Q(1), Q(1), Q(0))
        lo, hi = area_interval(locations, locations, w, *np)
        self.assertEqual(hi - lo, sharp_width(locations, w, *np))
        self.assertLess(hi - lo, sharp_width((Q(1), Q(6)), w, *np))

    def test_inconsistent_reading_and_zero_slope_limit(self):
        x = (Q(0), Q(1))
        self.assertIsNone(area_interval(x, [Q(0), Q(2)], Q(1), Q(0), Q(0), Q(1), Q(0)))
        self.assertEqual(area_interval(x, [Q(0), Q(2)], Q(1), Q(0), Q(0), Q(1), Q(1, 2)), (Q(1, 2), Q(3, 2)))
