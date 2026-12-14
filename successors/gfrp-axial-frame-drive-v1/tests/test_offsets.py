"""Authored cases for the joint registration offset and its graph certificate."""

from fractions import Fraction as Q
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_offsets import certify
from offsets import best


class OffsetTests(unittest.TestCase):
    def test_shared_middle_frame_and_the_last_frame_edge(self):
        observed = ((Q(2), Q(2)), (Q(0), Q(0)))
        spans = (1, 1)
        lower = upper = (Q(3), Q(3))
        clearance = (Q(5), Q(5), Q(1))
        cell = [(Q(100), Q(100), lower, upper)]
        free = best(cell, observed, spans, clearance, guard=False)
        edge = best(cell, observed, spans, clearance, guard=True)
        self.assertEqual(free["radius_mm"], 2)
        self.assertEqual(free["frame_offsets_mm"], (-2, -1, 2))
        self.assertEqual(edge["radius_mm"], 3)
        self.assertEqual(edge["frame_offsets_mm"], (-3, -2, 1))
        self.assertFalse(edge["attained"])
        self.assertEqual(certify([(lower, upper)], observed, spans, 3, clearance), (True, False, True))

    def test_exact_interior_energy_optimum(self):
        observed, spans = ((Q(0), Q(0)), (Q(0), Q(0))), (1, 2)
        lower = upper = (Q(-1), Q(1))
        clearance = (Q(1), Q(1), Q(1))
        cell = [(Q(100), Q(105), lower, upper)]
        result = best(cell, observed, spans, clearance, guard=True)
        self.assertEqual(result["radius_mm"], 0)
        self.assertEqual(result["energy_J_m2"], Q(205, 2))
        self.assertTrue(result["attained"])
        self.assertEqual(certify([(lower, upper)], observed, spans, 0, clearance), (True, True, True))

    def test_geometry_can_be_strict_at_the_unguarded_optimum(self):
        lower, upper = (Q(1), Q(1)), (Q(2), Q(2))
        observed = ((Q(3), Q(3)), (Q(0), Q(0)))
        clearance = (Q(5), Q(1), Q(5))
        result = best([(Q(0), Q(1), lower, upper)], observed, (1, 1), clearance, guard=True)
        self.assertTrue(result["attained"])
        self.assertEqual(result["radius_mm"], Q(1, 2))
        self.assertEqual(result["frame_offsets_mm"], (Q(1, 2), Q(-1, 2), Q(1, 2)))

    def test_exact_optimization_matches_graph_on_120_affine_fixtures(self):
        random = Random(3004)
        for _ in range(120):
            lower = tuple(Q(random.randrange(10)) for _ in range(2))
            upper = tuple(value + random.randrange(1, 5) for value in lower)
            values = [Q(random.randrange(12)) for _ in range(2)]
            observed = tuple((x, x + 1) for x in values)
            spans = tuple(random.randrange(1, 5) for _ in range(2))
            clearances = tuple(Q(random.randrange(1, 10)) for _ in range(3))
            cell = [(Q(100), Q(105), lower, upper)]
            for guard in (False, True):
                result = best(cell, observed, spans, clearances, guard=guard)
                certificate = certify([(lower, upper)], observed, spans, result["radius_mm"],
                                      clearances if guard else None)
                self.assertEqual(certificate, (True, result["attained"], True))
