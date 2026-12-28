from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import linear
import record
import study


class RateSharingTests(unittest.TestCase):
    def setUp(self):
        self.layout = {'groups': [{'scope': name, 'gamma': str(Q(i, 10)), 'variable': f'{name}{i}'}
                                   for name in ('a', 'b') for i in range(1, 9)]}

    def test_source_gap_rows_are_abs_value_constraints(self):
        rows = study.coupling(self.layout)
        self.assertEqual(len(rows), 16)
        for r in rows:
            self.assertEqual(audit.bound_row(r, self.layout, [], Q(0), None, None, None), r)
        self.assertEqual(rows[0]['coefficients'], {'a1': 1, 'b1': -1, 'D': -1})
        self.assertEqual(rows[1]['coefficients'], {'a1': -1, 'b1': 1, 'D': -1})

    def test_midpoint_trim_is_an_equality(self):
        a = {'kind': 'BRIDGE_UPPER', 'row_id': 'G:z:U', 'coefficients': {'Z': Q(1), 'high': Q(-4)}, 'bound': Q(2)}
        b = {'kind': 'BRIDGE_LOWER', 'row_id': 'G:z:L', 'coefficients': {'Z': Q(-1), 'low': Q(4)}, 'bound': Q(-2)}
        c, d = study.trimmed_rows([a, b], Q(1, 2))
        self.assertEqual(c['coefficients'], {'Z': Q(1), 'high': Q(-2), 'low': Q(-2)})
        self.assertEqual(c['coefficients'], {k: -v for k, v in d['coefficients'].items()})
        self.assertEqual(study.trimmed_rows([a, b], Q(0)), [a, b])

    def test_complete_frontier_recovers_inner_vertex(self):
        coords = [(Q(0), Q(3)), (Q(1), Q(1)), (Q(2), Q(0))]
        def entry(d, e, ident):
            return {'query_id': ident, 'primal': {'D': d, 'E': e}}
        endpoints = entry(*coords[0], 'left'), entry(*coords[2], 'right')
        queries = {v['query_id']: v for v in endpoints}
        def ask(w):
            d, e = min(coords, key=lambda pair: pair[1]+w*pair[0])
            q = entry(d, e, f'q{len(queries)}')
            queries[q['query_id']] = q
            return q
        intervals = study.cover(endpoints, ask, 3)
        self.assertEqual(len(intervals), 2)
        self.assertEqual(intervals[0]['right'], intervals[1]['left'])
        self.assertEqual(study.half(intervals, queries, Q(0), Q(3)), Q(3, 4))

    def test_two_proposal_arithmetics_certify_same_rational_optimum(self):
        model = record.old.ancestor('model')
        tableau = record.old.ancestor('simplex')
        rows = [{'row_id': 'floor', 'coefficients': {'E': Q(-3)}, 'bound': Q(-2)},
                {'row_id': 'second', 'coefficients': {'D': Q(-1)}, 'bound': Q(-4)}]
        target = {'E': Q(-1), 'D': Q(-2, 3)}
        for arithmetic, eps in [('float', '1e-10'), ('decimal', '1e-35')]:
            with self.subTest(arithmetic=arithmetic):
                basis = linear.propose(tableau, rows, ['E', 'D'], target, arithmetic, eps, False, 100)
                x, y = linear.reconstruct(model, ['E', 'D'], rows, target, basis)
                self.assertEqual(x, {'E': Q(2, 3), 'D': Q(4)})
                self.assertEqual([r['weight'] for r in y if r['row_id'] == 'floor'], [Q(1, 3)])

    def test_singular_exact_proposal_is_refused(self):
        model = record.old.ancestor('model')
        rows = [{'row_id': 'a', 'coefficients': {'E': Q(-1)}, 'bound': Q(-1)},
                {'row_id': 'b', 'coefficients': {'E': Q(-2)}, 'bound': Q(-2)}]
        with self.assertRaisesRegex(AssertionError, 'singular exact basis'):
            linear.reconstruct(model, ['E', 'D'], rows, {'E': Q(-1)},
                               {'active_row_ids': ['a', 'b'], 'basic_variable_ids': ['E', 'D']})

    def test_warm_tableau_changes_objective_with_exact_verification(self):
        model = record.old.ancestor('model')
        tableau = record.old.ancestor('simplex')
        rows = [{'row_id': 'sum-floor', 'coefficients': {'E': Q(-1), 'D': Q(-1)}, 'bound': Q(-3)},
                {'row_id': 'E-floor', 'coefficients': {'E': Q(-1)}, 'bound': Q(-1)}]
        previous, first_goal = [], {'E': Q(-1), 'D': Q(-1, 2)}
        first = linear.propose(tableau, rows, ['E', 'D'], first_goal, 'float', '1e-10', False, 100, accepted=previous)
        self.assertEqual(linear.reconstruct(model, ['E', 'D'], rows, first_goal, first)[0], {'E': 1, 'D': 2})
        next_goal = {'E': Q(-1), 'D': Q(-2)}
        after = linear.propose(tableau, rows, ['E', 'D'], next_goal, 'warm_or_float', '1e-10', False, 100, previous[0])
        self.assertEqual(after['method'], 'warm')
        self.assertEqual(linear.reconstruct(model, ['E', 'D'], rows, next_goal, after)[0], {'E': 3, 'D': 0})

    def test_left_endpoint_maps_shared_rates_by_nominal_load(self):
        original = {'minimum_mm': '3/2', 'primal': {'z1': '4', **{f'r{i}': str(i) for i in range(1, 9)}},
                    'layout': {'groups': [{'gamma': str(Q(i, 10)), 'variable': f'r{i}'} for i in range(1, 9)]}}
        x = record.shared_start({**self.layout, 'blocks': [{'variable': 'z1'}]}, original)
        self.assertEqual(x['D'], 0)
        self.assertEqual(x['E'], Q(3, 2))
        self.assertEqual(x['z1'], 4)
        self.assertTrue(all(x[f'a{i}'] == x[f'b{i}'] == i for i in range(1, 9)))
