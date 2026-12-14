from collections import Counter
from fractions import Fraction as Q
import unittest

from audit_spatial import Profile, independent_metrics
from run_spatial import outside_contrast
from spatial import measurements, width_enclosures, within_width


class SpatialTests(unittest.TestCase):
    def test_fractional_threshold_crossings(self):
        nodes = [(Q(0), Q(0)), (Q(10), Q(7))]
        answer = within_width(nodes, (Q(1), Q(3)))
        self.assertEqual(answer, [Q(10, 7), Q(20, 7), Q(40, 7)])
        self.assertEqual(width_enclosures(answer, 10),
                         {"below": [14, 15], "inside": [28, 29], "above": [57, 58]})

    def test_flat_band_end_is_inside(self):
        nodes = [(Q(0), Q(1)), (Q(2), Q(1)), (Q(3), Q(3)), (Q(5), Q(3))]
        self.assertEqual(within_width(nodes, (Q(1), Q(3))), [0, 5, 0])

    def test_staggered_knots_and_independent_integral(self):
        a = Profile(tuple(map(Q, (0, 2, 6))), tuple(map(Q, (0, 1, 1))))
        b = Profile(tuple(map(Q, (0, 3, 6))), tuple(map(Q, (1, 4, 1))))
        args = (a, b), (Q(-1), Q(1)), list(map(Q, (0, 1, 4, 6))), (Q(1), Q(2)), 10000
        value, mask = measurements(*args)
        self.assertEqual((value, mask), independent_metrics(*args, Counter()))
        self.assertEqual(value["common"]["minimum"], 0)
        self.assertEqual(value["common"]["maximum"], 3)
        self.assertEqual(value["common"]["mean"], Q(5, 3))

    def test_strip_contrast_cancels_uniform_offsets(self):
        a = Profile(tuple(map(Q, (0, 2, 4, 6))), tuple(map(Q, (0, 1, 1, 0))))
        b = Profile(tuple(map(Q, (0, 2, 4, 6))), tuple(map(Q, (0, 4, 4, 0))))
        c = Profile(b.positions, tuple(x + 5 for x in b.extension))
        layout = list(map(Q, (0, 2, 4, 6)))
        contrasts = [outside_contrast(measurements((a, row), (-1, 1), layout, None, 1)[0], layout) for row in (b, c)]
        self.assertEqual(contrasts, [Q(3, 2), Q(3, 2)])


if __name__ == "__main__":
    unittest.main()
