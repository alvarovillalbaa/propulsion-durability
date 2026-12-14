from fractions import Fraction as Q
from unittest import TestCase

from audit import check_witness, merged
from geometry import certify_six, gap_cost, grid_search, worst_omission
from study import HERE, load
from witness import construct


class FaultAreaTests(TestCase):
    def test_six_site_convex_exclusion(self):
        cert = load(HERE/"protocol.json")["six_site_certificate"]
        self.assertEqual(certify_six(cert), Q(37,200))
        self.assertGreater(certify_six(cert), Q(1,6))

    def test_exact_integer_grid_and_nonconvex_union(self):
        design = grid_search(10,1,3,1)
        self.assertEqual(design["worst_gap_cost_mm2"], worst_omission(design["sites_mm"],10,1)[0])
        self.assertLessEqual(gap_cost((Q(5,2),Q(15,2)),10), design["worst_gap_cost_mm2"])
        self.assertEqual(merged([(1,2),(2,3),(7,8)]), [[1,3],[7,8]])

    def test_continuous_witness_approaches_a_sharp_gap_with_same_reports(self):
        sites = tuple(map(Q,(0,3,7,10)))
        fit = Q(2),Q(1),Q(2),Q(1,4)
        best, omitted = worst_omission(sites,10,2)
        data = construct(sites,Q(10),fit,omitted)
        self.assertEqual(check_witness(data,sites,Q(10),fit,Q(45)+Q(3,2)*best),2)
