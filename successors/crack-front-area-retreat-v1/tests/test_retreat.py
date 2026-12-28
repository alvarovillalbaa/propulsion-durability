from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_retreat import optimize
from retreat import lower_coordinates, threshold

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crack-front-area-v1"))
from area import area_interval
sys.path.pop(0)


class RetreatTests(unittest.TestCase):
    def test_relaxation_can_make_a_negative_area_change_feasible(self):
        def pair(r):
            cap = {"shared": Q(0)}
            value = optimize((Q(5),), (Q(2),), (Q(1)+r,), Q(10), (Q(0), Q(0), Q(0)), Q(0), Q(0), cap, area_interval)
            return lower_coordinates(value, 10*r)["shared"]

        self.assertIsNone(pair(Q(0))["ordered"])
        self.assertEqual(pair(Q(1))["ordered"], (Q(-10), Q(-10)))
        self.assertEqual(pair(Q(2))["ordered"], (Q(-10), Q(-10)))
        self.assertEqual(pair(Q(2))["uncoupled"], (Q(-10), Q(-10)))

    def test_unshifted_witness_and_unbounded_status_are_preserved(self):
        fitted = {"shared": {"ordered": (Q(8), Q(10)), "uncoupled": (Q(0), Q(10)),
                            "lower_shift_mm": (Q(1), Q(1))},
                  "independent": {"ordered": None, "uncoupled": None}}
        shifted = lower_coordinates(fitted, Q(8))
        self.assertEqual(shifted["shared"]["ordered"], (Q(0),Q(2)))
        self.assertEqual(shifted["shared"]["lower_shift_mm"], (Q(1),Q(1)))
        self.assertIsNone(shifted["independent"]["ordered"])

    def test_positive_frontier_checks_the_next_lattice_value(self):
        result = threshold(lambda r: {"ordered": (Q(1)-2*r,Q(2))}, Q(1,100), 200)
        self.assertEqual(result["last_positive_mm"], Q(49,100))
        self.assertEqual(result["first_nonpositive_mm"], Q(1,2))
        self.assertEqual(result["lower_at_nonpositive_mm2"], Q(0))

    def test_no_positive_bound_and_right_censoring(self):
        self.assertIsNone(threshold(lambda r: {"ordered": (Q(0),Q(1))}, Q(1,100), 200)["last_positive_mm"])
        record = threshold(lambda r: {"ordered": (Q(10)-r,Q(11))}, Q(1,100), 200)
        self.assertEqual(record["last_positive_mm"], Q(2))
        self.assertTrue(record["right_censored"])
