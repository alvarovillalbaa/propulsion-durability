"""Cover shared-energy coupling, strict boundaries and width exclusions."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_shared import certificates
from run_shared import Chain, compare
from shared import solve


def single(a, b, end=Q(100)):
    return Chain(((Q(a), Q(b)),), (1,), (Q(100), end))


class SharedDriveTests(unittest.TestCase):
    def test_equal_energy_couples_two_otherwise_independent_optima(self):
        ramp = (Q(0), Q(4))
        donors = [(Q(0), Q(4), ramp, ramp)]
        groups = {"a": single(1, 1), "b": single(3, 3)}
        report = compare(donors, groups)
        self.assertEqual(report["separate_energies"]["radius_mm"], 0)
        self.assertEqual(report["shared_energy"]["energy_J_m2"], 2)
        self.assertEqual(report["shared_energy"]["radius_mm"], Q(1, 2))
        self.assertEqual(certificates([(ramp, ramp)], groups, Q(0)), (False, False, True))
        self.assertEqual(certificates([(ramp, ramp)], groups, Q(1, 2)), (True, True, True))

    def test_edge_infimum_can_be_open(self):
        coupon = (Q(3), Q(3))
        groups = {"a": single(1, 1, Q(1, 2))}
        result = solve([(Q(0), Q(0), coupon, coupon)], groups)
        self.assertEqual(result["radius_mm"], Q(3, 2))
        self.assertFalse(result["attained"])
        self.assertEqual(certificates([(coupon, coupon)], groups, Q(3, 2)), (True, False, True))

    def test_separate_coordinates_check_strictness_at_common_larger_radius(self):
        coupon = (Q(3), Q(3))
        cards = compare([(Q(0), Q(0), coupon, coupon)],
                        {"a": single(1, 1, Q(1, 2)), "b": single(-1, -1)})
        self.assertFalse(cards["individual_minima"]["a"]["attained"])
        self.assertTrue(cards["separate_energies"]["attained"])
        self.assertEqual(cards["separate_energies"]["radius_mm"], 2)

    def test_offsets_cannot_narrow_the_measured_rate_spread(self):
        donors = [(Q(0), Q(1), (Q(1), Q(2)), (Q(2), Q(3)))]
        self.assertIsNone(solve(donors, {"a": single(0, 2)}))
