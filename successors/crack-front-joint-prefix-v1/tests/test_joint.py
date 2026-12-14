from fractions import Fraction as Q
import unittest

from audit_joint import direct_bounds
from joint import extrema, interval, sites_and_heights


class JointTubeTests(unittest.TestCase):
    def test_intermediate_band_can_strengthen_initial_to_last_lower(self):
        fit = Q(1), Q(1), Q(0)
        rows = sites_and_heights((Q(6),), ((Q(0),), (Q(3),), (Q(1),)), Q(2), Q(0), Q(0))
        bounds = [interval(rows,Q(24),fit,Q(0),Q(5),Q(2),Q(0),joint) for joint in (False,True)]
        self.assertEqual(bounds[0]["area_interval_mm2"][0], 0)
        self.assertGreater(bounds[1]["area_interval_mm2"][0], 0)
        self.assertEqual(bounds[0]["area_interval_mm2"][1], bounds[1]["area_interval_mm2"][1])
        direct_bounds(rows,[0,1,2],Q(24),fit,Q(0),Q(5),Q(2),Q(0),bounds[1])

    def test_exact_probe_coincidence_excludes_diameter_credit(self):
        rows = [((Q(10),Q(0)),), ((Q(10),Q(1)),), ((Q(10),Q(0)),)]
        card = interval(rows,Q(30),(Q(1),Q(1),Q(5)),Q(0),Q(2),Q(0),Q(0),True)
        self.assertEqual(card["status"], "incompatible_fronts")
        self.assertEqual(card["conflict"]["excess_mm"], 1)

    def test_linear_rate_can_empty_the_global_box(self):
        rows = [((Q(10),Q(0)),)] * 4
        card = interval(rows,Q(30),(Q(1),Q(1),Q(0)),Q(0),Q(2),Q(2),Q(0),True)
        self.assertEqual(card, {"status": "empty_shift_domain"})

    def test_window_minimum_can_be_interior(self):
        # Integrating |x-1| on a one-unit window is minimized when centered.
        parts = [(Q(0),Q(1),Q(-1),Q(1)),(Q(1),Q(2),Q(1),Q(-1))]
        self.assertEqual(extrema(parts,Q(1),Q(-1),Q(0),True),(Q(1,4),Q(-1,2)))
