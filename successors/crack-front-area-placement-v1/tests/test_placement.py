from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

from placement_area import bounds, coefficients, point_value, strip_vertices

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"crack-front-area-v1"))
from area import area_interval


class PlacementTests(unittest.TestCase):
    def test_quad_matches_direct_area_at_both_signs_and_interior_shift(self):
        sites = Q(2),Q(5),Q(8)
        values = Q(4),Q(5),Q(6)
        span = Q(10)
        fit = Q(3,2),Q(1,2),Q(1,4)
        err = Q(1,10)
        expression = coefficients(sites,values,span,fit,err,area_interval)
        for delta in (Q(-1),Q(0),Q(1,3),Q(1)):
            sites2 = tuple(x+delta for x in sites)
            self.assertEqual(point_value(expression,delta),area_interval(sites2,values,span,*fit,err))

    def test_shared_shift_has_quadratic_width_cost_even_around_flat_reports(self):
        sites = Q(2),Q(6)
        span,fit = Q(8),(Q(1),Q(1),Q(0))
        old = coefficients(sites,(Q(2),Q(2)),span,fit,Q(0),area_interval)
        new = coefficients(sites,(Q(3),Q(3)),span,fit,Q(0),area_interval)
        nominal = bounds(old,new,((Q(0),Q(0)),))
        shared = bounds(old,new,strip_vertices(Q(1),Q(0)))
        self.assertEqual(shared,(nominal[0]-2,nominal[1]+2))

    def test_strip_vertices_include_corner_and_edge_intersections(self):
        self.assertEqual(set(strip_vertices(Q(5),Q(5,2))),
                         {(-5,-5),(5,5),(-5,Q(-5,2)),(Q(-5,2),-5),(5,Q(5,2)),(Q(5,2),5)})
        self.assertEqual(strip_vertices(Q(0),Q(0)),((0,0),))


if __name__=="__main__":
    unittest.main()
