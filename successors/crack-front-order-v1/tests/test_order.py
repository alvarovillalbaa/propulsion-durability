from fractions import Fraction as Q
import unittest

from order import local_witness, scalar_radius, translation_certificate, width_above


class OrderTests(unittest.TestCase):
    def test_effective_retreat_width_uses_strict_affine_crossings(self):
        grid = [Q(0), Q(2), Q(4), Q(5)]
        self.assertEqual(width_above(grid, [0, 2, 2, 1], Q(1), 10), [4, 4])
        self.assertEqual(width_above(grid, [0, 2, 2, 1], Q(2), 10), [0, 0])
        self.assertEqual(width_above([Q(0), Q(1)], [0, 3], Q(1), 10), [Q(6, 10), Q(7, 10)])

    def test_local_corrections_can_be_smaller_than_translations(self):
        scans = [[8, 0], [6, 6], [7, 4]]
        self.assertEqual(local_witness(scans, 1), [[7, -1], [7, 5], [7, 5]])
        self.assertEqual(translation_certificate([2, 2]), (2, [-2, 0, 2], (0, 2)))

    def test_forward_slack_resets_and_preserves_signed_edges(self):
        self.assertEqual(translation_certificate([3, -1, 2, -6, 1]), (2, [-2, 1, 0, 2, -2, -1], (0, 3)))
        self.assertEqual(translation_certificate([-3, -1]), (0, [0, 0, 0], (0, 0)))

    def test_scalar_comparison_keeps_nonconsecutive_extremes(self):
        self.assertEqual(scalar_radius([1, 5, 4, 3]), 1)
        self.assertEqual(scalar_radius([1, 2, 3]), 0)
