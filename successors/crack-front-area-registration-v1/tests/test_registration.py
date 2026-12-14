from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

from paired_area import compare, maximize_1d, maximize_pair

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"crack-front-area-v1"))
from area import cone_integral


class PairedAreaTests(unittest.TestCase):
    def test_rational_interior_quadratic_maximum(self):
        layout = (Q(1),Q(3)),Q(4),Q(1)
        lines = [(Q(0),Q(1)),(Q(0),Q(-1))]
        self.assertEqual(maximize_1d([lines],(Q(-1),Q(1)),layout,cone_integral),(2,0))

    def test_drift_face_can_replace_infeasible_free_optimum(self):
        geometry = (Q(1,2),),Q(1),Q(0)
        interval = Q(-1),Q(1)
        before,after = [(Q(0),Q(1))],[(Q(0),Q(-1))]
        for drift in (None,Q(1,4),Q(0)):
            result,(x,y) = maximize_pair(before,after,interval,interval,geometry,cone_integral,drift)
            target = 2 if drift is None else drift
            self.assertEqual(result,target)
            self.assertEqual(x-y,target)

    def test_shared_axial_shift_cancels_for_area_difference(self):
        sites = (Q(1),Q(3))
        width = Q(4)
        fit = Q(1),Q(1),Q(0)
        _,result = compare(sites,width,fit,(Q(2),Q(2)),(Q(3),Q(3)),
                           (Q(1,10),Q(0),Q(1,20),Q(1,20),Q(0)),cone_integral)
        a,b = result["shared_shift_and_tilt"]["bounds_mm2"]
        self.assertEqual(result["shared_shift"]["bounds_mm2"],(a,b))
        self.assertEqual(result["affine_free"]["bounds_mm2"],(a-Q(4,5),b+Q(4,5)))
        self.assertEqual(result["bounded_drift"]["bounds_mm2"],(a-Q(1,5),b+Q(1,5)))


if __name__=="__main__":
    unittest.main()
