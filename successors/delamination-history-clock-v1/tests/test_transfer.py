from fractions import Fraction as Q
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from figure import clipped_y
from independent import exposure
from study import bind_solver, fit_card, increment, primitive, target_report


class HistoryClockTests(unittest.TestCase):
    def test_polygon_extrema_at_strip_edges(self):
        shape = [(Q(0),Q(0)),(Q(2),Q(3)),(Q(2),Q(5)),(Q(0),Q(1))]
        vals = clipped_y(shape,Q(1,2),Q(3,2))
        self.assertEqual((min(vals),max(vals)),(Q(3,4),Q(4)))

    def test_exact_segment_integral(self):
        for H in (0,75,100,250):
            for a,b in ((0,100),(100,200),(200,300)):
                self.assertEqual(primitive(b,H)-primitive(a,H),exposure(a,b,H))

    def test_uses_same_fit_and_changes_only_the_horizon(self):
        fitted={'horizon_cycles':200,'rate_mm_per_cycle':Q(1,100),'transient_mm_per_cycle':Q(1,100)}
        rows=[[0,100,Q(2),Q(19,10),Q(21,10)]]
        output=target_report(rows,fitted,fitted,100,200)
        self.assertEqual(output['forecasts_mm'],{'constant':[Q(1)],'exposure':[Q(7,4)],'blocks':[Q(3,2)]})
        self.assertEqual(output['reading_sensitivity_mm'],[Q(-1,4),Q(-1,4)])
        same=target_report(rows,fitted,fitted,200,200)
        self.assertEqual(same['forecasts_mm']['exposure'],same['forecasts_mm']['blocks'])

    def test_bound_solver_recovers_exact_nonnegative_fit(self):
        protocol=json.loads((Path(__file__).resolve().parents[1]/'protocol.json').read_bytes())
        solver=bind_solver(protocol)
        rate,gain,H=Q(1,1000),Q(1,500),200
        rows=[(a,a+100,increment(a,a+100,H,rate,gain)) for a in (0,100,200)]
        card=fit_card(rows,H,solver)
        self.assertEqual((card['rate_mm_per_cycle'],card['transient_mm_per_cycle'],card['donor_SSE_mm2']),
                         (rate,gain,0))


if __name__=='__main__':
    unittest.main()
