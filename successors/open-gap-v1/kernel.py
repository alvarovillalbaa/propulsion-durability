"""Exact optimal-face certificates and explicit strictly interior approximants."""
from fractions import Fraction as F
import record

def equalities(case):
    lay = case['layout']
    rows = [{'id': 'optimal_E', 'coefficients': {'E': F(1)}, 'bound': F(case['minimum_adjustment_mm'])}]
    sums = dict.fromkeys(lay['variables'], F(0))
    for r in case['dual_support']:
        weight = F(r['weight'])
        assert weight > 0
        rows.append({'id': r['row_id'], 'coefficients': {n: F(v) for n, v in r['coefficients'].items()}, 'bound': F(r['bound'])})
        for n, v in r['coefficients'].items():
            sums[n] += weight*F(v)
    for n, v in sums.items():
        reduced = v-(-1 if n == 'E' else 0)
        assert reduced >= 0
        if reduced:
            rows.append({'id': 'zero:'+n, 'coefficients': {n: F(1)}, 'bound': F(0)})
    assert len({r['id'] for r in rows}) == len(rows)
    return rows

def eliminate(rows, variables, columns):
    """RREF with exact signed provenance, including the augmented constant."""
    k = len(rows)
    a = [[r['coefficients'].get(n, F(0)) for n in variables]+[r['bound']]+
         [F(i == j) for j in range(k)] for i, r in enumerate(rows)]
    rank = 0
    basis = []
    for col in columns:
        p = next((i for i in range(rank, k) if a[i][col]), None)
        if p is None:
            continue
        a[rank], a[p] = a[p], a[rank]
        q = a[rank][col]
        a[rank] = [v/q for v in a[rank]]
        for i in range(k):
            if i != rank and a[i][col]:
                q = a[i][col]
                a[i] = [v-q*w for v, w in zip(a[i], a[rank])]
        basis.append((col, a[rank]))
        rank += 1
    assert all(any(row[:len(variables)]) or not row[len(variables)] for row in a)
    return basis

def obstruction(case, blocks):
    lay = case['layout']
    variables = lay['variables']
    eq = equalities(case)
    constraints = record.ancestor('audit')
    orders = [list(range(len(variables))),
              [i for i, n in enumerate(variables) if n.startswith('r')]+[i for i, n in enumerate(variables) if not n.startswith('r')],
              list(reversed(range(len(variables))))]
    attempts = []
    for order_no, order in enumerate(orders):
        basis = eliminate(eq, variables, order)
        for edge in case['dual_support']:
            if edge['kind'] not in ['BRIDGE_LOWER', 'BRIDGE_UPPER']:
                continue
            opposite = constraints.constraint({**edge, 'kind': 'BRIDGE_UPPER' if edge['kind'] == 'BRIDGE_LOWER' else 'BRIDGE_LOWER'}, lay, blocks)
            rem = [F(opposite['coefficients'].get(n, 0)) for n in variables]
            weights = [F(0)]*len(eq)
            bound = F(0)
            for col, row in basis:
                q = rem[col]
                if q:
                    rem = [v-q*w for v, w in zip(rem, row)]
                    bound += q*row[len(variables)]
                    weights = [v+q*w for v, w in zip(weights, row[len(variables)+1:])]
            margin = opposite['bound']-bound
            accepted = max(rem) <= 0 and margin > 0
            attempts.append({'column_order': order_no, 'edge': edge['row_id'], 'nonpositive_remainder': max(rem) <= 0,
                             'margin_mm': margin, 'accepted': accepted})
            if accepted:
                return {'forced_tight_edge': edge['row_id'], 'opposite': opposite,
                        'equality_weights': {r['id']: w for r, w in zip(eq, weights) if w},
                        'nonnegative_variable_weights': {n: -v for n, v in zip(variables, rem) if v},
                        'opposite_slack_lower_bound_mm': margin,
                        'search': {'method': 'exact_RREF_then_nonpositive_remainder', 'selected_column_order': order_no,
                                   'attempts': attempts}, 'all_closed_optima': True,
                        'conclusion': 'infimum_not_attained'}
    raise ValueError('No exact optimal-face obstruction found; do not infer nonattainment from a single endpoint witness')

def seed(case, blocks):
    lay = case['layout']
    source = {b['block_id']: b for b in blocks}
    rates = {}
    for scope in sorted({g['scope'] for g in lay['groups']}):
        for rank, g in enumerate([g for g in lay['groups'] if g['scope'] == scope], 1):
            rates[g['variable']] = F(rank)
    beta = {}
    for name in case['records']:
        local = [m for m in lay['blocks'] if m['record'] == name]
        beta[local[0]['variable']] = F(0)
        for left, right in zip(local, local[1:]):
            last = source[left['block_id']]['points'][-1][1]
            gap = right['origin_N']-last
            assert gap > 0
            v, w = rates[left['rate_variable']]/1000, rates[right['rate_variable']]/1000
            beta[right['variable']] = beta[left['variable']]+v*(last-left['origin_N'])+F(gap, 2)*(v+w)
    E = max(abs(beta[m['variable']]+rates[m['rate_variable']]*F(n-m['origin_N'], 1000)-F(y, 10000))
            for m in lay['blocks'] for _, n, y in source[m['block_id']]['points'])
    x = {'E': E, **rates, **{m['variable']: beta[m['variable']]+E-F(m['first_y_mm']) for m in lay['blocks']}}
    assert set(x) == set(lay['variables']) and min(x.values()) >= 0 and E >= F(case['minimum_adjustment_mm'])
    return x

def interpolate(x, strict, epsilon):
    assert 0 < epsilon <= 1 and set(x) == set(strict)
    return {n: (1-epsilon)*F(x[n])+epsilon*F(strict[n]) for n in x}

def profile(case, x, blocks, label, epsilon, strict):
    model = record.ancestor('model')
    witness = model.witness(case, case['layout'], x, blocks)
    if strict:
        assert all(F(b['gap_lower_N']) < b['chosen_switch_N'] < F(b['gap_upper_N']) for b in witness['bridges'])
    return {'label': label, 'epsilon': epsilon, 'strictly_interior': strict, 'primal_vector': x,
            'allowance_mm': x['E'], 'excess_over_infimum_mm': x['E']-F(case['minimum_adjustment_mm']), 'witness': witness}

def run_case(case, blocks, epsilons):
    old = {n: F(v) for n, v in case['primal_vector'].items()}
    s = seed(case, blocks)
    profiles = [profile(case, old, blocks, 'closed_optimum', F(0), False),
                profile(case, s, blocks, 'midpoint_seed', F(1), True)]
    profiles += [profile(case, interpolate(old, s, F(e)), blocks, 'mixture:'+e, F(e), True) for e in epsilons]
    return {'case_id': case['case_id'], 'records': case['records'], 'sharing': case['sharing'],
            'infimum_mm': old['E'], 'infimum_equals_closed_minimum': True, 'attained': False,
            'strict_seed_allowance_mm': s['E'], 'nonattainment_certificate': obstruction(case, blocks), 'profiles': profiles}
