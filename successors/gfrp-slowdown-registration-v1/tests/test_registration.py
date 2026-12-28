from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_registration import direct
from audit_spatial import Profile
from registration import limits, locations, threshold, windows


class RegistrationTest(unittest.TestCase):
    def test_window_clipping_and_interior_minimum(self):
        curve = Profile(tuple(map(Q, (0, 1, 3, 4))), tuple(map(Q, (2, 0, 4, 4))))
        self.assertEqual(list(windows(curve, Q(1), Q(1), map(Q, (0, 2, 4)))), [(0, 1), (0, 1), (4, 3)])
        self.assertEqual(list(windows(curve, Q(-1), Q(1), map(Q, (0, 2, 4)))), [(-2, 0), (-4, 3), (-4, 3)])
        self.assertEqual(locations([curve], Q(1, 2), (Q(0), Q(4))),
                         list(map(Q, (0, "1/2", "3/2", "5/2", "7/2", 4))))

    def test_joint_attaining_witness_and_axial_allowance(self):
        base = Profile((Q(0), Q(8)), (Q(0), Q(8)))
        middle = Profile(base.positions, (Q(3), Q(11)))
        edges = tuple(map(Q, (2, 3, 5, 6)))
        result = limits((base, middle, base), (-1, 2, -1), Q(1), edges, strip=True)
        report = result["common"]
        self.assertEqual(report["minimum_mm_per_cycle"], 2)
        self.assertEqual(report["target_transverse_mm"], 2)
        self.assertEqual(report["source_transverse_mm"], (3, 1, 3))
        self.assertEqual(report["axial_allowance_erasing_strict_slowdown_mm"], Q(1, 2))
        self.assertEqual(result["strip"]["target_transverse_mm"], 3)
        exhaustive = direct((base, middle, base), (-1, 2, -1), Q(1), edges, Counter())
        self.assertEqual(exhaustive[Q(2)], (2, (3, 1, 3)))

    def test_bracket_and_censoring(self):
        base = Profile((Q(0), Q(8)), (Q(0), Q(8)))
        curves = (base, Profile(base.positions, (Q(3), Q(11))), base)
        weights, domain = (-1, 2, -1), (Q(2), Q(6))
        radii = list(map(Q, (0, 1, 2)))
        reports = [limits(curves, weights, r, domain)["common"] for r in radii]
        crossing = threshold(curves, weights, domain, reports, radii, Q(1, 1024))
        self.assertEqual(crossing["mm"], [Q(1535, 1024), Q(3, 2)])
        self.assertEqual(crossing["endpoint_certificates"][1]["minimum_mm_per_cycle"], 0)
        self.assertEqual(threshold(curves, weights, domain, reports[:2], radii[:2], Q(1, 1024)),
                         {"status": "beyond_range", "tested_through_mm": 1})


if __name__ == "__main__":
    unittest.main()
