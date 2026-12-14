from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_corrected import PublisherText, bind
from audit_coupon import audit_input


class CorrectedPresentationTests(unittest.TestCase):
    def test_measured_coupon_source_reads_with_original_medians(self):
        _, inputs, _, _ = bind()
        source = inputs[2]
        name = "E 01"
        path = source["tapes"][name]
        original = source["coupon"]["coupons"][name]
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "literal sorted source records"):
            audit_input(path, original, source["plan"])
        count, bins = audit_input(PublisherText(path), original, source["plan"])
        self.assertEqual(count, original["raw_rows"])
        self.assertTrue(bins)
        self.assertEqual(path.read_bytes(), before)
