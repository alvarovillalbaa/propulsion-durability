from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import normal_fit
from screen import Fit, Transfer, corner_fits, corner_ordinates, fit_at


class DonorCornerTests(unittest.TestCase):
    def test_two_nonnegative_fit_boundaries(self):
        self.assertEqual(fit_at(200,(Q(2),Q(1),Q(1)),Q(3),Q(1)),Fit(200,Q(3,2),Q(0),Q(9,2)))
        self.assertEqual(fit_at(200,(Q(2),Q(3),Q(5)),Q(2),Q(7,2)),Fit(200,Q(0),Q(7,10),Q(49,20)))

    def test_gray_accumulation_reproduces_explicit_normal_equations(self):
        grid = [0,100,200,300]
        boxes = [[(Q(0),Q(0)),(Q(1),Q(11,10)),(Q(2),Q(21,10)),(Q(3),Q(31,10))],
                 [(Q(0),Q(0)),(Q(2),Q(22,10)),(Q(3),Q(31,10)),(Q(4),Q(41,10))]]
        horizons = [100,200,400]
        seen = set()
        for code, fit in corner_fits(grid,boxes,horizons):
            self.assertEqual(fit,normal_fit(grid,corner_ordinates(boxes,code),horizons))
            seen.add(code)
        self.assertEqual(seen,set(range(64)))

    def test_joint_screen_cannot_prune_a_better_witness(self):
        transfer = Transfer([0,100,200],[(Q(0),Q(0)),(Q(1),Q(2)),(Q(3),Q(4))],100,200)
        fits = [Fit(200,Q(1,100),g,Q(0)) for g in (Q(0),Q(1,100),Q(2,100))]
        cases = [transfer.marginal(i,fit) for i,fit in enumerate(fits)]

        def joint(boxes,x,y):
            # The extrema are measured using the full piecewise-affine solver for this example.
            from run import import_file, JOINT
            engine = import_file('test_joint_solver',JOINT/'joint.py')
            return engine.bounds(boxes,x,y)

        actual,_ = transfer.exact_extrema(cases,joint)
        all_values = [joint(transfer.boxes,*transfer.predictions(fit)) for fit in fits]
        self.assertEqual(actual['lower']['MAE_difference_mm'],min(v['lower']['MAE_difference_mm'] for v in all_values))
        self.assertEqual(actual['upper']['MAE_difference_mm'],max(v['upper']['MAE_difference_mm'] for v in all_values))


if __name__=='__main__':
    unittest.main()
