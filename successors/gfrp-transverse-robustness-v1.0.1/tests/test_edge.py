"""A translated frame can require correction even with a wide rate envelope."""

from fractions import Fraction as Q
import unittest
from unittest.mock import patch

from run_edge_corrected import closed_region, shared


class EdgeTests(unittest.TestCase):
    def test_negative_single_frame_clearance_sets_the_radius(self):
        chains = {"plate": shared.Chain(((Q(10), Q(10)),), (1,), (Q(10), Q(-1)))}
        cells = [(Q(0), Q(1), (Q(0), Q(0)), (Q(20), Q(20)))]
        with patch.object(shared, "region", closed_region):
            card = shared.solve(cells, chains)
            larger = shared.solve(cells, chains, Q(101, 100))
        self.assertEqual(card["radius_mm"], 1)
        self.assertFalse(card["attained"])
        self.assertEqual(card["chains"]["plate"]["remaining_edge_clearance_mm"][-1], 0)
        self.assertTrue(larger["attained"])
