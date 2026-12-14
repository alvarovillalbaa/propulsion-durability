from fractions import Fraction as Q
import unittest

from audit import spatial_max
from registration import Layout, compare, max_of_floor, tilt_domain


class RegistrationTests(unittest.TestCase):
    def test_shared_registration_cancels_absolute_offset_and_matched_tilt(self):
        layout = Layout((Q(2), Q(8)), Q(10), Q(0), Q(0), Q(0))
        outcome = compare(layout, (Q(3), Q(3)), (Q(4), Q(4)), Q("0.5"), Q("0.2"), Q(0))
        self.assertEqual(outcome["affine_free"], (Q(0), Q(2)))
        self.assertEqual(outcome["shared_offset"], (Q(1), Q(1)))
        self.assertEqual(outcome["shared_offset_and_tilt"], (Q(1), Q(1)))

    def test_disjoint_tilt_faces_mean_shared_registration_is_contradictory(self):
        layout = Layout((Q(2), Q(8)), Q(10), Q(0), Q(0), Q(0))
        early = (Q(4), Q("4.6"))
        late = (Q(7), Q("6.4"))
        self.assertEqual(tilt_domain(layout, early, Q(1), Q(0)), (Q(1), Q(1)))
        outcome = compare(layout, early, late, Q(1), Q(1), Q(0))
        self.assertIsNotNone(outcome["affine_free"])
        self.assertIsNone(outcome["shared_offset_and_tilt"])

    def test_intersections_include_an_interior_tilt_optimum(self):
        self.assertEqual(max_of_floor([(Q(1), Q(1)), (Q(2), Q(-2))], (Q(-1), Q(1))), Q(4, 3))

    def test_spatial_polygons_recover_an_interior_probe_gap_peak(self):
        layout = Layout((Q(2), Q(8)), Q(10), Q(1), Q(1), Q(0))
        exact = compare(layout, (Q(0), Q(0)), (Q(3), Q(3)), Q(0), Q(0), Q(0))
        self.assertEqual(exact["shared_offset_and_tilt"], (Q(0), Q(6)))
        top, count = spatial_max([Q(2), Q(8)], Q(10), Q(1), Q(1), [Q(3), Q(3)], [Q(0), Q(0)], (Q(0), Q(0)))
        self.assertEqual(top, Q(6))
        self.assertGreater(count, 0)


if __name__ == "__main__":
    unittest.main()
