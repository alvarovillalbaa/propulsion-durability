"""Discover and certify the five exact rate-gap frontiers."""
from fractions import Fraction as Q

import linear
import record


def trimmed_rows(rows, t):
    by_id = {r['row_id']: r for r in rows}
    result = []
    for row in rows:
        name = row['row_id']
        if row['kind'] in ('BRIDGE_UPPER', 'BRIDGE_LOWER'):
            a = row['coefficients']
            other = by_id[name[:-1]+('U' if name.endswith('L') else 'L')]
            b = other['coefficients']
            terms = {k: (1-t)*a.get(k, 0)-t*b.get(k, 0) for k in a.keys()|b.keys()}
            row = {**row, 'coefficients': {k: v for k, v in terms.items() if v},
                   'bound': (1-t)*row['bound']-t*other['bound']}
        result.append(row)
    return result


def coupling(layout):
    rows = []
    for gamma, a, b in record.gap_pairs(layout):
        for sign, end in [(1, '+'), (-1, '-')]:
            rows.append({'kind': 'RATE_GAP', 'row_id': 'D:'+gamma+':'+end, 'gamma': gamma, 'sign': sign,
                         'coefficients': {a: Q(sign), b: Q(-sign), 'D': Q(-1)}, 'bound': Q(0)})
    return rows


def profile(model, spec, layout, blocks, x, t):
    original = {k: x[k] for k in layout['variables']}
    witness = model.witness(spec, layout, original, blocks)
    for b in witness['bridges']:
        f = (b['chosen_switch_N']-b['gap_lower_N'])/(b['gap_upper_N']-b['gap_lower_N'])
        assert t <= f <= 1-t
    gaps = {g: x[a]-x[b] for g, a, b in record.gap_pairs(layout)}
    assert max(map(abs, gaps.values())) == x['D']
    return {'witness_sha256': record.result_digest(witness), 'source_checks': witness['source_point_checks'],
            'bridge_checks': len(witness['bridges']), 'signed_gaps_mm_per_1000': gaps}


def point(x):
    return x['primal']['D'], x['primal']['E']


def cover(endpoints, ask, cap):
    left, right = endpoints
    stack, pieces = [(left, right)], []
    calls = 0
    while stack:
        assert calls < cap, 'frontier support budget'
        a, b = stack.pop()
        da, ea = point(a)
        db, eb = point(b)
        assert da < db and ea > eb
        weight = (ea-eb)/(db-da)
        q = ask(weight)
        calls += 1
        d, e = point(q)
        assert e+weight*d <= ea+weight*da
        if e+weight*d == ea+weight*da:
            pieces.append({'left': a['query_id'], 'right': b['query_id'], 'certificate': q['query_id']})
        else:
            assert da < d < db and eb < e < ea
            stack.extend([(q, b), (a, q)])
    return pieces


def half(relations, values, e0, e1):
    target = (e0+e1)/2
    for piece in relations:
        a, b = (point(values[piece[k]]) for k in ('left', 'right'))
        if b[1] <= target <= a[1]:
            return a[0]+(b[0]-a[0])*(a[1]-target)/(a[1]-b[1])
    raise ValueError('half allowance outside frontier cover')


def scenario(j, p, prior, spec, layout, rows, model, simplex, blocks, capture):
    margin = p['margins'][j]
    t = Q(margin)
    independent, shared = (prior[margin, case] for case in (record.POOLED, record.SHARED))
    e0, e1 = Q(independent['minimum_mm']), Q(shared['minimum_mm'])
    assert e0 < e1
    left_x = record.shared_start(layout, shared)
    start = {'query_id': 'shared', 'primal': left_x, 'profile': profile(model, spec, layout, blocks, left_x, t)}
    variables = layout['variables']+['D']
    constraints = trimmed_rows(rows, t)+coupling(layout)
    cap = {'row_id': 'E:cap', 'kind': 'FREE_ALLOWANCE_CAP', 'coefficients': {'E': Q(1)}, 'bound': e0}
    queries, cache = [], {}

    def ask(weight=None):
        name = f'm{j}-q{len(queries):02d}'
        coefficients = {'D': Q(-1)} if weight is None else {'E': Q(-1), 'D': -weight}
        x, dual, basis = linear.discover(model, simplex, variables, constraints+[cap] if weight is None else constraints,
                                        coefficients, name, p, capture, cache)
        assert x['E'] >= e0
        entry = {'query_id': name, 'weight_for_gap': weight, 'primal': x, 'dual': dual, 'basis': basis}
        queries.append(entry)
        return entry

    terminal = ask()
    assert terminal['primal']['E'] == e0 and terminal['primal']['D'] > 0
    pieces = cover((start, terminal), ask, p['max_support_queries_per_margin'])
    points = {q['query_id']: q for q in [start]+queries}
    vertex_ids = {piece[k] for piece in pieces for k in ('left', 'right')}
    for q in queries:
        q['profile'] = profile(model, spec, layout, blocks, q['primal'], t) if q['query_id'] in vertex_ids else None
    return {'margin': margin, 'shared_origin': start, 'queries': queries, 'segments': pieces,
            'independent_limit_mm': e0, 'shared_allowance_mm': e1,
            'least_gap_for_independent_mm_per_1000': terminal['primal']['D'],
            'least_gap_for_half_penalty_mm_per_1000': half(pieces, points, e0, e1)}


def run(pin, p, capture):
    specs, prior, manifest, ledger, blocks = record.source(p)
    model = record.old.ancestor('model')
    simplex = record.old.ancestor('simplex')
    with record.old.open_record.old_modules() as old:
        hulls = old.parent()['block_hulls']
    spec = specs[record.POOLED]
    lay, rows = model.row_list(spec, blocks, hulls)
    assert record.pack(lay) == spec['layout']
    cases = [scenario(i, p, prior, spec, lay, rows, model, simplex, blocks, capture) for i, _ in enumerate(p['margins'])]
    queries = [q for case in cases for q in case['queries']]
    profiles = [q for q in queries if q['profile'] is not None]+[c['shared_origin'] for c in cases]
    counts = {'margins': len(cases), 'segments': sum(len(c['segments']) for c in cases), 'queries': len(queries),
              'profiles': len(profiles), 'source_prediction_checks': sum(x['profile']['source_checks'] for x in profiles),
              'bridge_checks': sum(x['profile']['bridge_checks'] for x in profiles),
              'dual_support_rows': sum(len(q['dual']) for q in queries),
              'basis_attempts': sum(q['basis']['attempts'] for q in queries),
              'basis_refusals': sum(q['basis']['refusals'] for q in queries),
              'original_queries_reused': sum(q['basis']['origin']=='original' for q in queries)}
    return {**record.header(pin, p, manifest, ledger), 'layout': lay, 'cases': cases, 'counts': counts}
