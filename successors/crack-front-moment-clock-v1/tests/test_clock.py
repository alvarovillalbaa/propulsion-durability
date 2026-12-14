from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clock import bounded_power, mean, origin_cycle, profile_at
from run import compare_pairs


class ClockTests(unittest.TestCase):
    def test_integer_bracket_contains_exact_power(self):
        exponent = Q(3753, 500)
        ratio = Q(5, 4)
        low, high = bounded_power(ratio, exponent, 10**9)
        exact_target = ratio**exponent.numerator
        self.assertLess(low**exponent.denominator, exact_target)
        self.assertGreater(high**exponent.denominator, exact_target)
        self.assertEqual(high - low, Q(1, 10**9))
        self.assertEqual(bounded_power(Q(3), Q(2), 100), (Q(9), Q(9)))

    def test_center_anchor_and_fractional_profile_are_exact(self):
        profiles = [SimpleNamespace(width_mean=Q(7)), SimpleNamespace(width_mean=Q(11))]
        t = origin_cycle([10, 70], [Q(6), Q(9)], Q("19/3"))
        self.assertEqual(t, Q("50/3"))
        self.assertEqual(mean(profile_at(profiles, [10, 70], t)), Q("67/9"))
        with self.assertRaisesRegex(ValueError, "observed support"):
            profile_at(profiles, [10, 70], Q(71))

    def test_reject_when_scaled_query_escapes_observed_range(self):
        def reading(n):
            return SimpleNamespace(at=lambda y: Q(n))
        donor = [SimpleNamespace(cycle=2, curve=reading(2)), SimpleNamespace(cycle=12, curve=reading(10))]
        target = [SimpleNamespace(cycle=1, curve=reading(6)), SimpleNamespace(cycle=5)]
        independent = SimpleNamespace(interpolate=lambda curve, sites: [curve.at(y) for y in sites])
        result = compare_pairs(target, donor, (Q(2), Q(2)), (1, 2, 3),
                               None, 10**9, None, independent)[0]
        self.assertEqual(result["status"], "query_outside_donor")
        self.assertEqual(result["donor_issue_cycle"], Q(7))
        self.assertEqual(result["donor_raw_query_cycle"], Q(11))
        self.assertEqual(result["donor_scaled_query_bracket_cycles"], [Q(15), Q(15)])


if __name__ == "__main__":
    unittest.main()
