"""T1 exact OLS/score identities and T2 authored source/prefix fixtures."""
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import block_model as model
import block_audit as audit
from block_totals import Aggregate, Score, row_result


def rows():
    return [(i*10, Q(1), 1 if i < 5 else 2, i*100, Q('0.001'), Q(1)) for i in range(10)]


def body(values):
    text = ';  '.join(model.LABELS)+';\r\n'
    for N, G, block, y, rate, ratio in values:
        text += f'{N} {float(G):.5f} {block} {y/10000:.4f} {float(rate):.8f} {float(ratio):.8f}\r\n'
    return text.encode()


class BlockControls(unittest.TestCase):
    def test_linear_slope(self):
        proof = model.calculate(rows(), 20, 20)
        self.assertEqual(proof[2][5], Q('0.001'))

    def test_primary_and_separate_source_parsers(self):
        expected = rows()
        self.assertEqual(model.parse(body(expected)), expected)
        self.assertEqual(audit.parse(body(expected))[0], expected)

    def test_nonmonotone_coordinates_preserved(self):
        data = rows()
        data[2] = (*data[2][:3], -1000, *data[2][4:])
        self.assertEqual(model.parse(body(data))[2][3], -1000)

    def test_negative_rate_preserved(self):
        data = [(N, G, block, -y, rate, ratio) for N, G, block, y, rate, ratio in rows()]
        self.assertEqual(model.calculate(data, 20, 20)[2][5], Q('-0.001'))

    def test_duplicate_cycle_refused(self):
        data = rows()
        data[1] = (0, *data[1][1:])
        with self.assertRaises(AssertionError):
            model.parse(body(data))

    def test_block_reentry_refused(self):
        data = rows()+[(100, Q(1), 1, 1000, Q(0), Q(0))]
        with self.assertRaises(AssertionError):
            model.parse(body(data))

    def test_nonfinite_source_refused(self):
        with self.assertRaises(AssertionError):
            model.parse(body(rows()).replace(b'0.0000', b'NaN', 1))

    def test_extra_column_refused(self):
        data = body(rows()).splitlines()
        data[1] += b' 1'
        with self.assertRaises(AssertionError):
            model.parse(b'\n'.join(data))

    def test_no_estimate_for_two_points(self):
        tape = model.calculate(rows(), 20, 20)
        self.assertIsNone(tape[1][5])

    def test_closed_window_includes_boundary(self):
        tape = model.calculate(rows(), 20, 20)
        self.assertEqual(tape[2][:2], [0, 2])

    def test_window_removes_older_points(self):
        tape = model.calculate(rows(), 20, 20)
        self.assertEqual(tape[3][:2], [1, 3])

    def test_block_change_clears_fit(self):
        tape = model.calculate(rows(), 20, 20)
        self.assertEqual(tape[5][:2], [5, 5])
        self.assertIsNone(tape[5][5])

    def test_target_never_crosses_block(self):
        self.assertEqual(model.calculate(rows(), 20, 20)[3][4], -1)

    def test_target_exact_horizon(self):
        self.assertEqual(model.calculate(rows(), 20, 20)[0][4], 2)

    def test_target_actual_gap_retained(self):
        data = [(0, Q(1), 1, 0, Q(0), Q(0)), (10, Q(1), 1, 1, Q(0), Q(0)), (35, Q(1), 1, 2, Q(0), Q(0))]
        tape = model.calculate(data, 20, 20)
        value = row_result(data, 0, tape[0], 0, 3, {'window_cycles':20,'future_horizon_cycles':20})
        self.assertEqual(value['actual_horizon_cycles'], 35)

    def test_no_imputed_source_end(self):
        values = rows()
        tape = model.calculate(values, 20, 20)
        item = row_result(values, 9, tape[9], 5, 10, {'window_cycles':20,'future_horizon_cycles':20})
        self.assertEqual(item['target_status'], 'SOURCE_END_BEFORE_HORIZON')

    def test_observer_excludes_source_rates(self):
        self.assertEqual(model.observation(rows()[0]), {'N':0,'block':1,'coordinate_1e4mm':0})

    def test_raw_extra_feature_refused(self):
        state = model.Online(20)
        value = model.observation(rows()[0])
        value['source_rate'] = Q(1)
        with self.assertRaises(AssertionError):
            state.push(value)

    def test_future_coordinate_invariance(self):
        data = rows()
        changed = model.altered(data, 20, 'future-coordinate-plus')
        self.assertEqual(model.prefix_rate(data, 20, 20), model.prefix_rate(changed, 20, 20))

    def test_source_rate_invariance(self):
        data = rows()
        self.assertEqual(model.prefix_rate(data, 20, 20), model.prefix_rate(model.altered(data, 20, 'all-source-rate'), 20, 20))

    def test_centred_uses_future(self):
        data = rows()
        changed = model.altered(data, 20, 'future-coordinate-plus')
        self.assertNotEqual(model.calculate(data, 20, 20)[2][6], model.calculate(changed, 20, 20)[2][6])

    def test_independent_batch_normal_equations(self):
        data = rows()
        counts = Counter()
        estimate = audit.Batch(data, counts).row(2, 0, 5, 20, 20)
        self.assertEqual(estimate, model.calculate(data, 20, 20)[2])
        self.assertEqual(counts['independent_normal_equations'], 4)

    def test_coordinate_and_cycle_translation_invariance(self):
        data = rows()
        translated = [(N+1000000, G, block, y+99999, rate, ratio) for N, G, block, y, rate, ratio in data]
        self.assertEqual(model.calculate(data, 20, 20), model.calculate(translated, 20, 20))

    def test_exact_linear_forecast(self):
        data = rows()
        tape = model.calculate(data, 20, 20)
        value = row_result(data, 2, tape[2], 0, 5, {'window_cycles':20,'future_horizon_cycles':20})
        self.assertEqual(value['errors_mm'][1], 0)
        self.assertEqual(value['errors_mm'][0], Q('-0.02'))

    def test_partial_and_mature_are_past_only(self):
        data = rows()
        tape = model.calculate(data, 20, 20)
        for i, expected in [(1,False),(2,True),(5,False)]:
            first, end = (0,5) if i < 5 else (5,10)
            value = row_result(data, i, tape[i], first, end, {'window_cycles':20,'future_horizon_cycles':20})
            self.assertEqual(value['mature'], expected)

    def test_quantized_score_encloses_one_third(self):
        score = Score()
        score.push(Q(1,3))
        result = score.result()
        low, high = result['mean_absolute_error_mm']
        self.assertLessEqual(low, Q(1,3))
        self.assertGreaterEqual(high, Q(1,3))
        self.assertLessEqual(high-low, Q(1,10**12))

    def test_signed_score_rounds_outward(self):
        score = Score()
        score.push(Q(-1,3))
        low, high = score.result()['mean_signed_error_mm']
        self.assertLessEqual(low, Q(-1,3))
        self.assertGreaterEqual(high, Q(-1,3))

    def test_empty_score_is_not_zero_accuracy(self):
        self.assertIsNone(Score().result()['mean_absolute_error_mm'])

    def test_common_score_denominators_match(self):
        data = rows()
        proof = model.calculate(data, 20, 20)
        total = Aggregate()
        for first, end in model.blocks(data):
            for i in range(first,end):
                total.push(row_result(data,i,proof[i],first,end,{'window_cycles':20,'future_horizon_cycles':20}))
        selected = [r['count'] for r in total.result()['scores'] if r['population']=='common_causal_support' and r['stratum']=='all' and r['arm'] in ['causal','persistence']]
        self.assertEqual(selected,[2,2])

    def test_registered_mutations_preserve_every_fixture_prefix(self):
        data = rows()
        tape = model.calculate(data,20,20)
        result = model.isolation(data,tape,20)
        self.assertTrue(result)
        self.assertTrue(all(r[3]==8 for r in result))


if __name__ == '__main__':
    unittest.main()
