"""Authored LP/bridge certificates; no complete real-source fit before freeze."""
import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import model
import record
import simplex
import study


def blocks(name='A', values=(0, 1, 5, 7)):
    return [{'block_id': name+':block:'+str(j+1), 'record': name, 'block_number': j+1, 'gamma': F(j+1, 3),
        'points': [(i, i*1000, int(F(values[i])*10000)) for i in range(2*j, 2*j+2)]} for j in range(2)]


def make(spec=None, data=None):
    data = blocks() if data is None else data
    spec = {'case_id': 'A:continuous', 'records': ['A'], 'sharing': 'record', 'parent_case_id': 'A:relaxed'} if spec is None else spec
    hulls = {b['block_id']: [r[0] for r in b['points']] for b in data}
    lay, rows = model.row_list(spec, data, hulls)
    A = [[r['coefficients'].get(n, F(0)) for n in lay['variables']] for r in rows]
    b = [r['bound'] for r in rows]
    c = [-1 if n == 'E' else 0 for n in lay['variables']]
    proposal = simplex.Tableau(A, b, c)
    _, active, basic = proposal.solve()
    seed = {'active_row_ids': [rows[i]['row_id'] for i in active], 'basic_variable_ids': [lay['variables'][i] for i in basic]}
    x, dual = model.reconstruct(lay, rows, seed)
    case = {**spec, 'layout': lay, 'minimum_adjustment_mm': x['E'], 'primal_vector': x, 'dual_support': dual,
        'dual_bound_mm': -sum(r['weight']*r['bound'] for r in dual), 'reduced_constraint_count': len(rows),
        'witness': model.witness(spec, lay, x, data), 'accepted_parent_minimum_mm': '0', 'continuity_extra_allowance_mm': x['E'],
        'screens': [{'allowance_mm': a, 'compatible': x['E'] <= F(a)} for a in ['0', '1/2']]}
    return case, lay, rows, data, hulls


class Controls(unittest.TestCase):
    def test_01_exact_continuity_cost(self):
        self.assertEqual(make()[0]['minimum_adjustment_mm'], F(1, 2))

    def test_02_no_extra_cost_control(self):
        self.assertEqual(make(data=blocks(values=(0, 1, 2, 3)))[0]['minimum_adjustment_mm'], 0)

    def test_03_coordinate_shift_invariance(self):
        self.assertEqual(make(data=blocks(values=(-2, -1, 3, 5)))[0]['minimum_adjustment_mm'], F(1, 2))

    def test_04_closed_gap_endpoint(self):
        b = make()[0]['witness']['bridges'][0]
        self.assertEqual(b['chosen_switch_N'], b['gap_lower_N'])

    def test_05_equal_rate_switch_not_identified(self):
        b = make(data=blocks(values=(0, 1, 2, 3)))[0]['witness']['bridges'][0]
        self.assertTrue(b['equal_rates_any_switch'])
        self.assertEqual(b['chosen_switch_N'], 1500)

    def test_06_rate_order_row(self):
        _, lay, rows, data, _ = make()
        r = next(r for r in rows if r['kind'] == 'RATE_ORDER')
        self.assertEqual(record.pack(audit.constraint(record.pack(r), lay, data)), record.pack(r))

    def test_07_all_constraint_reconstruction(self):
        _, lay, rows, data, _ = make()
        for r in rows:
            self.assertEqual(record.pack(audit.constraint(record.pack(r), lay, data)), record.pack(r))

    def test_08_independent_full_primal_dual_control(self):
        case, _, _, data, hulls = make()
        spec = {k: case[k] for k in ['case_id', 'records', 'sharing', 'parent_case_id']}
        parent = {'cases': [{'case_id': case['parent_case_id'], 'minimum_adjustment_mm': '0'}], 'block_hulls': hulls}
        self.assertEqual(audit.verify_case(record.pack(case), spec, data, parent, {'maximum_variables': 64, 'screens_mm': ['0', '1/2']}), (4, 1))

    def test_09_negative_dual_refused(self):
        c, lay, rows, _, _ = make()
        dual = copy.deepcopy(c['dual_support'])
        dual[0]['weight'] = -1
        with self.assertRaises(AssertionError):
            model.validate(lay, rows, c['primal_vector'], dual)

    def test_10_missing_dual_lower_refused(self):
        c, lay, rows, _, _ = make()
        with self.assertRaises(AssertionError):
            model.validate(lay, rows, c['primal_vector'], [])

    def test_11_source_row_reference_refused(self):
        _, lay, rows, data, _ = make()
        r = copy.deepcopy(next(r for r in rows if r['kind'].startswith('OBS_')))
        r['source_row'] = 999
        with self.assertRaises(StopIteration):
            audit.constraint(r, lay, data)

    def test_12_nonzero_duality_gap_refused(self):
        c, lay, rows, _, _ = make()
        dual = copy.deepcopy(c['dual_support'])
        for r in dual:
            r['weight'] /= 2
        with self.assertRaises(AssertionError):
            model.validate(lay, rows, c['primal_vector'], dual)

    def test_13_negative_RHS_phase(self):
        solver = simplex.Tableau([[-1]], [-2], [-1])
        x, _, _ = solver.solve()
        self.assertEqual(x, [2.0])

    def test_14_unbounded_float_proposal_refused(self):
        with self.assertRaises(ValueError):
            simplex.Tableau([[-1]], [0], [1]).solve()

    def test_15_infeasible_float_proposal_refused(self):
        with self.assertRaises(ValueError):
            simplex.Tableau([[-1], [1]], [-2, 1], [-1]).solve()

    def test_16_unknown_basis_variable_refused(self):
        _, lay, rows, _, _ = make()
        with self.assertRaises(AssertionError):
            model.reconstruct(lay, rows, {'active_row_ids': [rows[0]['row_id']], 'basic_variable_ids': ['unknown']})

    def test_17_singular_exact_basis_refused(self):
        with self.assertRaises(AssertionError):
            model.solve([[F(1), F(1)], [F(2), F(2)]], [F(1), F(2)])

    def test_18_rate_unit_conversion(self):
        c, lay, _, _, _ = make()
        for g in lay['groups']:
            self.assertEqual(c['primal_vector'][g['variable']], 1000*c['witness']['rates_mm_cycle'][g['variable']])

    def test_19_signed_intercepts_allowed(self):
        c = make(data=blocks(values=(-2, -1, 3, 5)))[0]
        self.assertLess(c['witness']['blocks'][0]['intercept_mm'], 0)

    def test_20_bridge_equivalence(self):
        c, _, _, data, _ = make()
        b = c['witness']['bridges'][0]
        l, r = c['witness']['blocks']
        NL, NR = data[0]['points'][-1][1], data[1]['points'][0][1]
        YL = l['intercept_mm']+l['rate_mm_cycle']*(NL-l['origin_N'])
        self.assertEqual(r['intercept_mm']-YL, l['rate_mm_cycle']*(b['chosen_switch_N']-NL)+r['rate_mm_cycle']*(NR-b['chosen_switch_N']))

    def test_21_endpoint_is_not_open_gap_claim(self):
        bridge = make()[0]['witness']['bridges'][0]
        self.assertFalse(bridge['physical_switch_identified'])
        self.assertFalse(bridge['gap_lower_N'] < bridge['chosen_switch_N'] < bridge['gap_upper_N'])

    def test_22_record_specific_pool_is_maximum(self):
        data = blocks('A')+blocks('B', (0, 1, 2, 3))
        earlier = []
        for name in ['A', 'B']:
            spec = {'case_id': name+':continuous', 'records': [name], 'sharing': 'record', 'parent_case_id': name+':relaxed'}
            earlier.append(make(spec, data)[0])
        spec = {'records': ['A', 'B'], 'sharing': 'record'}
        hulls = {b['block_id']: [r[0] for r in b['points']] for b in data}
        lay, rows = model.row_list(spec, data, hulls)
        x, _, _ = study.compose(lay, rows, earlier)
        self.assertEqual(x['E'], max(c['minimum_adjustment_mm'] for c in earlier))

    def test_23_cross_record_rate_sharing_can_cost(self):
        data = blocks('A', (0, 1, 2, 3))+blocks('B', (0, 3, 6, 9))
        c = make({'case_id': 'pool', 'records': ['A', 'B'], 'sharing': 'shared', 'parent_case_id': 'relaxed'}, data)[0]
        self.assertGreater(c['minimum_adjustment_mm'], 0)

    def test_24_physical_switch_promotion_refused(self):
        c, _, _, data, hulls = make()
        spec = {k: c[k] for k in ['case_id', 'records', 'sharing', 'parent_case_id']}
        parent = {'cases': [{'case_id': c['parent_case_id'], 'minimum_adjustment_mm': '0'}], 'block_hulls': hulls}
        c['witness']['bridges'][0]['physical_switch_identified'] = True
        with self.assertRaises(AssertionError):
            audit.verify_case(record.pack(c), spec, data, parent, {'maximum_variables': 64, 'screens_mm': ['0', '1/2']})


if __name__ == '__main__':
    unittest.main()
