from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_drive import admissible
from drive import compare, envelope_cells


class StripDriveTests(unittest.TestCase):
    def check(self, centers, rates, step, observed):
        result = compare(list(envelope_cells(centers, rates, step)), observed)
        overlap, whole, minimum = admissible(centers, rates, step, observed, Counter())
        self.assertEqual(result["overlap_drive_J_m2"], overlap)
        self.assertEqual(result["whole_strip_drive_J_m2"], whole)
        correction = result["best_uniform_rate_correction"]
        self.assertEqual(correction["absolute_mm_per_cycle"] if correction else None, minimum)
        return result

    def test_crossing_coupon_curves_can_leave_disjoint_drive_sets(self):
        tracks = {"a": {0: Q(1), 1: Q(5)}, "b": {0: Q(5), 1: Q(1)}}
        result = self.check((Q(0), Q(1)), tracks, Q(1), (Q(2), Q(4)))
        self.assertEqual(result["whole_strip_drive_J_m2"], [[0, Q(1, 4)], [Q(3, 4), 1]])

    def test_optimum_occurs_at_interior_energy_where_width_becomes_possible(self):
        tracks = {"a": {0: Q(4), 1: Q(3)}, "b": {0: Q(8), 1: Q(4)}}
        result = self.check((Q(0), Q(1)), tracks, Q(1), (Q(0), Q(3)))
        self.assertEqual(result["best_uniform_rate_correction"],
                         {"absolute_mm_per_cycle": Q(11, 3), "energy_J_m2": Q(1, 3),
                          "signed_mm_per_cycle": Q(11, 3)})
        self.assertEqual(result["whole_strip_drive_J_m2"], [])

    def test_gaps_and_unmatchable_spatial_spread(self):
        tracks = {"a": {0: Q(1), 2: Q(6)}, "b": {0: Q(3), 2: Q(8)}}
        result = self.check((Q(0), Q(2)), tracks, Q(1), (Q(2), Q(6)))
        self.assertEqual(result["overlap_drive_J_m2"], [[0, 0], [2, 2]])
        self.assertIsNone(result["best_uniform_rate_correction"])
