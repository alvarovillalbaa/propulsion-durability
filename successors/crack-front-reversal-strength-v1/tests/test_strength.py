from fractions import Fraction as Q
import unittest

from audit_strength import propagate
from strength import ZERO, branch_lines, envelope, reversal, witness


class StrengthTests(unittest.TestCase):
    def test_fixed_peak_and_unequal_cadence(self):
        box = [(Q(x), Q(x)) for x in (0, 10, 0)]
        for times, expected in [([Q(0), Q(1), Q(2)], Q(10)), ([Q(0), Q(1), Q(3)], Q(5))]:
            branches = branch_lines(box, times, Q(1))
            row = witness(branches, box, times, Q(1), Q(0))
            self.assertEqual(row["minimum"], expected)
            self.assertEqual(reversal(row["contrast_history_mm2"], times), expected)

    def test_exact_breakpoint_and_attainment(self):
        box = [(Q(x), Q(x)) for x in (0, 10, 0)]
        times = list(map(Q, (0, 1, 2)))
        branches = branch_lines(box, times, Q(1))
        self.assertEqual(envelope(branches, (Q(0), Q(8))), [
            {"bow_mm": [Q(0), Q(5)], "line": (Q(10), Q(-2))},
            {"bow_mm": [Q(5), Q(8)], "line": ZERO},
        ])
        for bow, expected in [(Q(2), Q(6)), (Q(5), Q(0)), (Q(8), Q(0))]:
            row = witness(branches, box, times, Q(1), bow)
            self.assertEqual(reversal(row["contrast_history_mm2"], times), expected)
            widened = [(lo - bow, hi + bow) for lo, hi in box]
            self.assertEqual(propagate(widened, times, row["pivot"], expected), row["contrast_history_mm2"])
            if expected:
                self.assertTrue(all(propagate(widened, times, i, expected, below=True) is None for i in range(3)))

    def test_order_and_shared_pivot(self):
        times = list(map(Q, (0, 1, 2, 3)))
        box = [(Q(x), Q(x)) for x in (10, 0, 3, 5)]
        branches = branch_lines(box, times, Q(1))
        row = witness(branches, box, times, Q(1), Q(0))
        self.assertEqual(row["minimum"], 0)
        self.assertEqual(row["pivot"], 1)
        self.assertEqual(row["contrast_history_mm2"], list(map(Q, (10, 0, 3, 5))))


if __name__ == "__main__":
    unittest.main()
