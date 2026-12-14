"""Small exact scale and shift-domain fixtures."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_scale import kernel,solve_probes
from scale import OBJECTIVE, model_rows, shift_box, triangle_radius, weighted_min


class Hat:
    positions = tuple(map(Q,(-1,0,1,2,3)))

    def __init__(self, top):
        self.top = Q(top)

    def at(self,x):
        return self.top*max(0,1-abs(x-1))


class ScaleTests(unittest.TestCase):
    def test_two_frame_exact_optimum(self):
        model,simplex,linear = kernel()
        frames = Hat(0),Hat(2)
        names,rows = model_rows(frames,(0,1),(Q(0),Q(0)),(Q(0),Q(2)),Q(1),Q(0))
        seed = linear.propose(simplex,rows,names,OBJECTIVE,"float","1e-10",False,100)
        point,_ = linear.reconstruct(model,names,rows,OBJECTIVE,seed)
        self.assertEqual(point["r"],Q(1,2))

    def test_scaled_triangle_lower_in_both_directions(self):
        self.assertEqual(triangle_radius((Q(0),Q(0)),(Q(2),Q(2)),Q(1)),Q(1,2))
        self.assertEqual(triangle_radius((Q(2),Q(2)),(Q(0),Q(0)),Q(1)),Q(1,2))

    def test_probe_capture_reads_enclosed_allowance(self):
        plan = {"reading_allowance_mm":"0","basis_attempts":[["float","1e-10",False]],
                "maximum_pivots":100,"maximum_restricted_rounds":10}
        fixtures = {"checkpoints":{"demo":[0,1]}},{"demo":(Hat(0),Hat(2))},(Q(0),Q(2)),Q(0),Q(1)
        solve,records = solve_probes((plan,fixtures,{},Q(1)),None)
        key,case = solve("demo",(0,1),(Q(0),Q(0)))
        self.assertEqual(case["point"]["r"],Q(1,2))
        self.assertEqual(set(records),{key})
        self.assertEqual(len(case["basis_history"]),2)

    def test_shift_crossings_and_partition(self):
        self.assertEqual(shift_box(Q(2),"01"),[(Q(-2),Q(0)),(Q(0),Q(2))])
        self.assertEqual(weighted_min(Hat(2),(Q(0),Q(2)),(Q(-1,2),Q(1,2)),{Q(1):Q(1)}),Q(1,2))
