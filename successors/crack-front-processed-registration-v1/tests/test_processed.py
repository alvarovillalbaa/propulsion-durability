from fractions import Fraction as Q
from random import Random
import unittest

from audit_processed import audit_window
from register import compare_line, line_ranges, match
from rgb import reconstruct_row


class ProcessedTests(unittest.TestCase):
    def test_rgb_filters_have_three_byte_predictor(self):
        source = bytes([10, 20, 30, 1, 2, 3])
        self.assertEqual(reconstruct_row(1, source, bytes(6)), bytes([10, 20, 30, 11, 22, 33]))

    def test_overlay_row_orientation_and_axial_offset(self):
        red = b"\xff\0\0"
        gray = b"\xa0\xa0\xa0"
        rows = [gray * k + red + gray * (7 - k) for k in (2, 3, 5)]
        table = ([Q(0), Q(1, 2), Q(1)], [Q(0), Q(1, 2), Q(3, 2)])
        result = compare_line(table, line_ranges(rows))
        self.assertEqual(result["forward"]["worst_axial_residual_mm"], 0)
        self.assertEqual(result["forward"]["median_origin_mm"], 1)
        self.assertGreater(result["reverse"]["worst_axial_residual_mm"], 0)

    def test_exact_texture_shift_and_tamper_rejection(self):
        rng = Random(72)
        values = [[rng.randrange(256) for x in range(15)] for y in range(15)]
        pack = lambda rows: [bytes(channel for v in r for channel in (v, v, v)) for r in rows]
        a = pack(values)
        b = pack([[(values[y + 1][x - 1] if y < 14 and x > 0 else 0) for x in range(15)] for y in range(15)])
        plan = {"sample_radius_px": 2, "sample_step_px": 1, "search_radius_xy_px": [2, 2],
                "minimum_positive_correlation_squared": "9/10", "near_best_correlation_squared_gap": "1/50"}
        result = match(a, b, (7, 7), [0, 0], plan)
        self.assertEqual(result["retained_xy_px"], [[1, -1]])
        self.assertEqual(result["maximum_correlation_squared"], 1)
        audit_window(a, b, (7, 7), [0, 0], plan, result)
        result["retained_xy_px"] += [[0, 0]]
        with self.assertRaisesRegex(ValueError, "retained displacement"):
            audit_window(a, b, (7, 7), [0, 0], plan, result)
