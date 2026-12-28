"""T2 authored controls; no reported source rows or fitted thresholds."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import inherited
import record
import scoring
import stream


def row(n,y,block=1): return (n,Q(1),block,y,Q(999),Q(999))
def line(): return [row(n,100*n) for n in range(0,61,10)]
def score(rows,window=20,horizon=20):
    proof=stream.calculate(rows,window,horizon)
    return scoring.summarize(rows,proof,list(inherited.primary().blocks(rows)),window)


class Chronology(unittest.TestCase):
    def test_three_points_required(self):
        proof=stream.calculate(line(),20,20)
        self.assertEqual([p[3] for p in proof[:3]],[None,None,Q(1,100)])

    def test_signed_line_preserved(self):
        proof=stream.calculate([row(n,-100*n) for n in range(0,61,10)],20,20)
        self.assertEqual(proof[-1][3:5],[Q(-1,100)]*2)

    def test_window_includes_boundary(self):
        self.assertEqual(stream.calculate(line(),20,20)[3][:2],[1,1])

    def test_reset_carry_differ_at_transition(self):
        rows=[row(n,100*n,1 if n<30 else 2) for n in range(0,61,10)]
        p=stream.calculate(rows,20,20)[3]
        self.assertEqual(p[:2],[3,1]); self.assertIsNone(p[3]); self.assertEqual(p[4],Q(1,100))

    def test_maturity_is_elapsed_in_own_epoch(self):
        rows=[row(n,100*n,1 if n<30 else 2) for n in range(0,61,10)]
        proof=stream.calculate(rows,20,20)
        self.assertEqual(proof[3][5:7],[False,True]); self.assertEqual(proof[5][5:7],[True,True])

    def test_global_target_crosses_segment(self):
        rows=[row(n,100*n,1 if n<30 else 2) for n in range(0,61,10)]
        self.assertEqual(stream.calculate(rows,20,20)[2][2],4)

    def test_first_observation_beyond_gap_without_interpolation(self):
        rows=[row(0,0),row(10,1),row(90,2)]
        result=score(rows)
        self.assertEqual(stream.calculate(rows,20,20)[0][2],2)
        self.assertEqual(result['maximum_actual_horizon_cycles'],90)

    def test_source_end_has_no_target(self):
        self.assertEqual([p[2] for p in stream.calculate(line(),20,20)[-2:]],[-1,-1])

    def test_matched_pair_has_same_count(self):
        for s in score(line())['scores']:
            self.assertEqual(s['left']['count'],s['right']['count'])

    def test_empty_crossing_groups_remain(self):
        result=score(line())
        empty=[s for s in result['scores'] if s['target_relation']=='CROSSES_SEGMENT']
        self.assertEqual(len(empty),12)
        self.assertTrue(all(s['status']=='NO_MATCHED_TARGETS' for s in empty))

    def test_exact_line_beats_persistence(self):
        s=next(s for s in score(line())['scores'] if s['group']=='RECORD' and s['target_relation']=='ALL_TARGETS'
            and s['support']=='ALL_ESTIMATED' and s['arm_left']=='RESET_RATE')
        self.assertEqual(s['status'],'LEFT_LOWER_MAE'); self.assertEqual(s['left']['mean_absolute_error_mm'],[0,0])

    def test_shared_error_cancels_directly(self):
        pair=scoring.Pair(); pair.push(Q(1,3),Q(-1,3))
        self.assertEqual(pair.result()['paired_mean_absolute_error_gap_mm'],[0,0])
        self.assertEqual(pair.result()['status'],'EXACT_ZERO_GAP')

    def test_subgrid_gap_remains_unresolved(self):
        pair=scoring.Pair(); pair.push(Q(1,10**13),Q(0))
        self.assertEqual(pair.result()['status'],'UNRESOLVED_AT_SCORE_GRID')

    def test_positive_gap_favors_right(self):
        pair=scoring.Pair(); pair.push(Q(-2),Q(1))
        self.assertEqual(pair.result()['status'],'RIGHT_LOWER_MAE')

    def test_all_future_and_unused_mutations_invariant(self):
        rows=line(); baseline=stream.prefix(rows,20,20); api=inherited.primary()
        for mutation in api.MUTATIONS:
            self.assertEqual(stream.prefix(api.altered(rows,20,mutation),20,20),baseline,mutation)

    def test_future_field_rejected(self):
        with self.assertRaises(ValueError): stream.Observer(20).push({'N':0,'block':1,'coordinate_1e4mm':0,'target':1})

    def test_missing_cutoff_rejected(self):
        with self.assertRaises(ValueError): stream.prefix(line(),21,20)

    def test_batch_prefix_agrees_on_authored_transition(self):
        import audit
        rows=[row(n,100*n,1 if n<30 else 2) for n in range(0,61,10)]
        for n in [0,20,30,50]:
            self.assertEqual(stream.prefix(rows,n,20),audit.prefix(rows,n,20,inherited.secondary()))

    def test_authored_continuation_half_gap(self):
        targets=[Q(1,50)+r*2000 for r in [Q(1,10000),Q(1,1000)]]
        self.assertEqual(targets,[Q(11,50),Q(101,50)])
        bound=abs(targets[1]-targets[0])/2; self.assertEqual(bound,Q(9,10))
        for z in [-10,0,Q(11,50),Q(28,25),Q(101,50),10]:
            self.assertGreaterEqual(max(abs(z-t) for t in targets),bound)

    def test_strict_json_rejects_duplicate(self):
        with self.assertRaises(ValueError): record.decode(b'{"x":1,"x":2}')


if __name__=='__main__': unittest.main()
