from fractions import Fraction as Q
import unittest

from audit_raw import runs_moments, verify_motion
from gray_png import paeth, unfilter
from markers import component_moments, pair_motion


class RawTests(unittest.TestCase):
    def test_png_row_predictors_and_modulo(self):
        self.assertEqual(unfilter(0, b"\x01\x06", b"aa"), b"\x01\x06")
        self.assertEqual(unfilter(1, b"\xfe\x09", b"aa"), b"\xfe\x07")
        self.assertEqual(unfilter(2, b"\xff\xff", b"\x01\x08"), b"\x00\x07")
        self.assertEqual(unfilter(3, b"\x03\x05", b"\x02\x06"), b"\x04\x0a")
        self.assertEqual(unfilter(4, b"\x02\x05", b"\x03\x06"), b"\x05\x0b")
        self.assertEqual(paeth(10, 20, 15), 15)

    def test_four_connected_moments_match_independent_runs(self):
        rows = [bytes(row) for row in ((0, 9, 9, 9, 9), (9, 0, 0, 9, 9), (9, 0, 9, 0, 9), (9, 9, 9, 9, 9))]
        expected = [(1, 3, 2), (3, 4, 4)]
        self.assertEqual(sorted(component_moments(rows, 3)), expected)
        self.assertEqual(sorted(runs_moments(rows, 3)), expected)

    def test_holdout_kept_out_of_affine_fit(self):
        a = [{"row": i, "column": j, "center_xy_px": [Q(j), Q(i)]} for i in range(4) for j in (0, 1)]
        b = [dict(r, center_xy_px=[x + 2 * y + (3 if y == 3 else 0), y + 1]) for r in a
             for x, y in (r["center_xy_px"],)]
        report = pair_motion(a, b, {3})
        self.assertEqual(report["holdout_max_abs_affine_px"], 3)
        self.assertEqual(report["holdout_max_abs_translation_px"], 7)
        verify_motion(a, b, {3}, report)
        report["holdout_max_abs_affine_px"] = 0
        with self.assertRaisesRegex(ValueError, "heldout errors"):
            verify_motion(a, b, {3}, report)
