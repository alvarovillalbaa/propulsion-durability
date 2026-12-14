from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_transfer import cell_bands, verify_minimum
from run_transfer import Chain, TARGET, minimize, resolved_cells


class LoadTransferTests(unittest.TestCase):
    def test_mapped_support_keeps_refusals_and_exact_intersection(self):
        cells=[(Q(100),Q(150),(Q(1),Q(2)),(Q(3),Q(4)))]
        self.assertEqual(list(resolved_cells(cells,Q(2))),[])
        (a,b,_),=list(resolved_cells(cells,Q(5,4)))
        self.assertEqual((a,b),(Q(100),Q(120)))

    def test_middle_frame_is_shared_by_adjacent_intervals(self):
        chain=Chain(((Q(3),Q(3)),(Q(3),Q(3))),(1,1),(Q(10),)*3)
        tracks={"only":{Q(1):Q(1)}}
        raw=[(Q(1),Q(1),(Q(1),Q(1)),(Q(1),Q(1)))]
        row=minimize({TARGET:chain},list(resolved_cells(raw,Q(1))),Q(1),Q(1))
        self.assertEqual(row["widening_mm_per_cycle"],1)
        verify_minimum(row,{TARGET:chain},cell_bands(tracks,[Q(1)],Q(1),Q(1)),
                       Q(1),Q(1),tracks,[Q(1)],Q(1),Counter())

    def test_geometrical_refusal_precedes_rate_fit(self):
        chain=Chain(((Q(0),Q(0)),),(1,),(Q(-2),Q(1)))
        self.assertIsNone(minimize({TARGET:chain},[],Q(1),Q(1)))


if __name__=="__main__":
    unittest.main()
