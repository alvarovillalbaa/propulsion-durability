import sys
import unittest
from bisect import bisect_right
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_kernel import bisect_boundary, norm, roster, tangents
from audit_kernel import independent_envelope


class OpticalKernelTests(unittest.TestCase):
    def test_exact_capacity_at_piece_boundaries(self):
        h = Q(2)
        self.assertEqual(norm(h,0),0)
        self.assertEqual(norm(h,h),Q(8,3))
        self.assertEqual(norm(h,2*h),Q(23,6))
        self.assertEqual(norm(h,3*h),4)
        self.assertEqual(norm(h,4*h),4)

    def test_polygon_encloses_norm_and_tightens_old_bound(self):
        h = Q(3,2)
        edges,lines = tangents(h,8)
        ref_edges,ref_lines = independent_envelope(h,8)
        self.assertEqual((list(edges),lines),(ref_edges,ref_lines))
        for i in range(201):
            d = h*i/50
            m,c = lines[bisect_right(edges,d)]
            self.assertLessEqual(norm(h,d),m*d+c)
            self.assertLessEqual(m*d+c,min(3*h*h*d/8,h**3/2))

    def test_roster_and_unresolved_probe(self):
        self.assertEqual(roster((Q(0),Q(4)),Q(1)),[(0,1,2,3),(1,2,3,4)])
        lo,hi,history = bisect_boundary(Q(0),Q(1),5,lambda _: "unresolved")
        self.assertEqual((lo,hi,history),(0,1,[[Q(1,2),"unresolved"]]))


if __name__ == "__main__":
    unittest.main()
