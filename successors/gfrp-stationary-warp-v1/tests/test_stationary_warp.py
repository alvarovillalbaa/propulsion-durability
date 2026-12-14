from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_stationary_warp import Candidate, Cubic, basis, scan
from audit_stationary_warp import CumulativeJerk, dual_row, verify_upper


class Line:
    positions = [Q(0), Q(3)]

    def __init__(self, slope):
        self.slope = slope

    def at(self, q):
        return self.slope*q


class StationaryWarpTests(unittest.TestCase):
    def test_exact_cubic_three_ways(self):
        knots = list(map(Q, range(4)))
        jerk = list(map(Q, (1, -2, 3)))
        a, b = Cubic(knots, jerk), CumulativeJerk(knots, jerk)
        for k in range(13):
            x = Q(k, 4)
            self.assertEqual(a.at(x)[0], b.at(x))
            self.assertEqual(a.at(x)[0], sum(v*c for v, c in zip(jerk, basis(knots, x), strict=True)))

    def test_rows_and_literal_whole_strip_scan(self):
        data = ([Line(Q(1)), Line(Q(2))], [0, 1], [Q(1), Q(2)], Q(1), Q(1, 40),
                list(map(Q, range(4))), {})
        shifts, cap = [Q(0), Q(1, 2)], Q(1, 3)
        spec = Candidate(data, shifts, cap)
        for key in ("cap:1", "0:1:4/3:1", "0:1:5/3:-1"):
            row = spec.row(key)
            coeff, bound = dual_row(data, shifts, cap, key)
            self.assertEqual(row["coefficients"], {k: v for k, v in coeff.items() if v})
            self.assertEqual(row["bound"], bound)
        witness = {"third_derivative_per_mm2": [cap, cap, -cap], "axial_endpoints_mm": [[0, 0], [0, 0]]}
        bounds, cuts = scan(spec, witness, 3)
        self.assertEqual(cuts, [])
        self.assertEqual(verify_upper({"residual_subdivision_depth": 3}, data, shifts,
                                      {"continuous_pairs": bounds, "witness": witness}, cap), 2)
