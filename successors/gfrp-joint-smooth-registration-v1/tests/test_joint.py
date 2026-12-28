from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_joint import graph, solve_offsets
from audit_joint import constraints, check_certificate


class JointWitnessTests(unittest.TestCase):
    def test_exact_joint_cycle_even_though_each_pair_can_choose_offsets(self):
        ranges = {key: tuple(map(Q, bound)) for key, bound in
                  {"0/1": (0, 1), "1/2": (0, 1), "0/2": (-1, 1)}.items()}
        cycles = (0, 1, 2)
        rows = graph(cycles, Q(1), Q(0), ranges)
        self.assertEqual(rows, constraints(cycles, Q(1), Q(0), ranges))
        result = solve_offsets(len(cycles), rows)
        self.assertEqual(check_certificate(result, rows, len(cycles)), "infeasible")

    def test_feasible_offsets_supply_a_single_reading_trajectory(self):
        ranges = {"0/1": (Q(-1, 4), Q(0)), "1/2": (Q(-1, 8), Q(1, 8)), "0/2": (Q(-3, 8), Q(1, 8))}
        cycles, rate, error = (0, 1, 2), Q(1), Q(1, 16)
        rows = graph(cycles, rate, error, ranges)
        result = solve_offsets(len(cycles), rows)
        self.assertEqual(check_certificate(result, rows, len(cycles)), "attained")
        o = result["offsets_mm"]
        values = [Q(0), Q(-1, 4), Q(-3, 8)]
        y = [a+b for a, b in zip(values, o, strict=True)]
        z = [max(h-error+min(Q(0), (c-d)*rate) for h, d in zip(y, cycles, strict=True)) for c in cycles]
        self.assertTrue(all(abs(a-b) <= error for a, b in zip(y, z, strict=True)))
        self.assertTrue(all(Q(0) <= b-a <= rate for a, b in zip(z, z[1:])))
