from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_optics import allowed_segments, divided_weights, find_shifts, scales
from audit_shared_optics import direct_kernel, independently_excluded


class SharedOpticsTests(unittest.TestCase):
    def test_exact_kernel_mass_variation_and_triplet_factor(self):
        three = list(map(Q, range(3)))
        four = list(map(Q, range(4)))
        self.assertEqual(scales(list(zip(three, divided_weights(three)))), (None, Q(1, 2)))
        actual = scales(list(zip(four, divided_weights(four))))
        self.assertEqual(actual, (Q(1, 2), Q(3, 8)))
        self.assertEqual(direct_kernel(four)[1:], actual)

    def test_continuous_two_sided_shift_intersection(self):
        samples = [(Q(-1), Q(-2), Q(0)), (Q(1), Q(2), Q(0))]
        self.assertEqual(allowed_segments(samples, Q(0), Q(1)), [(Q(-1, 2), Q(1, 2))])

    def test_hulls_can_pass_when_the_disjoint_shift_domains_are_impossible(self):
        domains = {(0, 1): [(Q(-2), Q(-1)), (Q(1), Q(2))],
                   (1, 2): [(Q(0), Q(0))], (0, 2): [(Q(0), Q(0))]}
        self.assertEqual(find_shifts(domains, Q(5), 3, 20)[0], "excluded")
        self.assertTrue(independently_excluded(domains, Q(5), 3, 20)[0])
        domains[1, 2] = [(Q(1), Q(1))]
        self.assertEqual(find_shifts(domains, Q(5), 3, 20)[0], "passes_necessary_checks")
