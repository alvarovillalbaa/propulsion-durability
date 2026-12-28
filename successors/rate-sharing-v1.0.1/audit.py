"""Rebuild the full-source profiles and the complete supporting-line cover."""
from fractions import Fraction as Q

import record


def bound_row(ref, layout, blocks, margin, floor, parent_math, source):
    kind = ref['kind']
    if kind == 'FREE_ALLOWANCE_CAP':
        assert floor is not None
        return {'row_id': 'E:cap', 'kind': kind, 'coefficients': {'E': Q(1)}, 'bound': floor}
    if kind != 'RATE_GAP':
        return parent_math.strengthened(ref, layout, blocks, margin, source)
    gamma = ref['gamma']
    group = sorted((g for g in layout['groups'] if g['gamma'] == gamma), key=lambda r: r['scope'])
    assert len(group) == 2 and len({g['scope'] for g in group}) == 2
    a, b = (g['variable'] for g in group)
    sign = ref['sign']
    assert type(sign) is int and sign in (-1, 1)
    return {'row_id': 'D:'+gamma+':'+('+' if sign == 1 else '-'), 'kind': kind, 'gamma': gamma,
            'sign': sign, 'coefficients': {a: Q(sign), b: Q(-sign), 'D': Q(-1)}, 'bound': Q(0)}


def verify_profile(row, spec, layout, blocks, margin, parent):
    x = {k: Q(v) for k, v in row['primal'].items()}
    assert set(x) == set(layout['variables']) | {'D'}
    d = x.pop('D')
    assert d >= 0
    w = parent.evaluate(spec, layout, blocks, x, strict=bool(margin))
    for bridge in w['bridges']:
        a, b, s = (bridge[k] for k in ('gap_lower_N', 'gap_upper_N', 'chosen_switch_N'))
        assert a+margin*(b-a) <= s <= b-margin*(b-a)
    rates = {}
    for r in layout['groups']:
        rates.setdefault(r['gamma'], []).append((r['scope'], x[r['variable']]))
    assert len(rates) == 8 and all(len(pair) == 2 for pair in rates.values())
    diff = {g: sorted(r)[0][1]-sorted(r)[1][1] for g, r in rates.items()}
    assert d == max(map(abs, diff.values()))
    info = {'source_checks': w['source_point_checks'], 'bridge_checks': len(w['bridges']),
            'witness_sha256': record.result_digest(w), 'signed_gaps_mm_per_1000': diff}
    assert record.pack(info) == row['profile']
    return d, x['E']


def verify_dual(query, layout, blocks, margin, floor, parent_math, source):
    w = query['weight_for_gap']
    target = {'D': Q(-1)} if w is None else {'E': Q(-1), 'D': -Q(w)}
    if w is not None:
        assert Q(w) > 0 and floor is None
    names = layout['variables']+['D']
    totals = dict.fromkeys(names, Q(0))
    bound, seen = Q(0), set()
    for raw in query['dual']:
        weight = Q(raw['weight'])
        ref = bound_row(raw, layout, blocks, margin, floor, parent_math, source)
        assert record.pack({**ref, 'weight': weight}) == raw and weight > 0
        assert raw['row_id'] not in seen
        seen.add(raw['row_id'])
        bound += weight*ref['bound']
        for name, c in ref['coefficients'].items():
            totals[name] += c*weight
    assert all(v >= target.get(n, 0) for n, v in totals.items())
    assert bound == sum(c*Q(query['primal'][n]) for n, c in target.items())
    return target, seen


def verify_proposals(query, objective, support, p):
    b = query['basis']
    stage = record.basis_stage(b['origin'])
    settings = record.load(stage/'protocol.json')['basis_attempts'] if b['origin'] == 'original' else p['basis_attempts']
    selection = record.child(stage, b['path'])
    assert selection.parent == stage/'results/bases' and record.sha(selection) == b['sha256']
    log = record.load(selection)
    assert log['objective'] == record.pack(objective)
    attempts = log['attempts']
    assert 0 < b['attempts'] == len(attempts) <= len(settings)
    assert b['refusals'] == len(attempts)-1
    for i, a in enumerate(attempts):
        path = record.child(stage, a['path'])
        assert path.parent == selection.parent and record.sha(path) == a['sha256']
        obj = record.load(path)
        assert obj['settings'] == settings[i]
        assert a['status'] == ('PASS' if i == len(attempts)-1 else 'REFUSED')
        if a['status'] == 'REFUSED':
            assert 'reason' in a
    basis = obj['basis']
    assert support <= set(basis['active_row_ids'])
    assert 0 <= basis['pivots'] <= p['max_pivots']
    assert all(Q(q) == 0 for n, q in query['primal'].items() if n not in basis['basic_variable_ids'])
    return len(attempts), b['refusals']


def verify_case(value, p, spec, layout, blocks, prior, margin, source, parent_math, parent):
    t = Q(margin)
    assert value['margin'] == margin
    shared, independent = [Q(prior[margin, k]['minimum_mm']) for k in (record.SHARED, record.POOLED)]
    assert (Q(value['shared_allowance_mm']), Q(value['independent_limit_mm'])) == (shared, independent)
    origin = value['shared_origin']
    assert origin['query_id'] == 'shared'
    assert verify_profile(origin, spec, layout, blocks, t, parent) == (0, shared)
    queries = value['queries']
    assert 2 <= len(queries) <= 1+p['max_support_queries_per_margin']
    assert queries[0]['weight_for_gap'] is None
    coordinates = {origin['query_id']: (Q(0), shared)}
    n_attempts = n_refusals = supports = 0
    indexed = {}
    vertices = {edge[k] for edge in value['segments'] for k in ('left', 'right')}
    for i, query in enumerate(queries):
        name = query['query_id']
        assert name not in coordinates
        if name in vertices:
            d, e = verify_profile(query, spec, layout, blocks, t, parent)
        else:
            assert query['profile'] is None
            d, e = (Q(query['primal'][n]) for n in ('D', 'E'))
        coordinates[name] = d, e
        indexed[name] = query
        if i == 0:
            assert e == independent and d == Q(value['least_gap_for_independent_mm_per_1000'])
        else:
            assert query['weight_for_gap'] is not None
        target, support = verify_dual(query, layout, blocks, t, independent if i == 0 else None, parent_math, source)
        a, r = verify_proposals(query, target, support, p)
        n_attempts += a
        n_refusals += r
        supports += len(support)
    left_expected, used, half = 'shared', set(), None
    target = (independent+shared)/2
    for edge in value['segments']:
        assert edge['left'] == left_expected
        da, ea = coordinates[edge['left']]
        db, eb = coordinates[edge['right']]
        assert da < db and ea > eb
        k = Q(indexed[edge['certificate']]['weight_for_gap'])
        dc, ec = coordinates[edge['certificate']]
        assert ea+k*da == eb+k*db == ec+k*dc
        if eb <= target <= ea:
            half = db-(target-eb)*(db-da)/(ea-eb)
        used.update((edge['left'], edge['right'], edge['certificate']))
        left_expected = edge['right']
    assert left_expected == queries[0]['query_id'] and used == coordinates.keys()
    assert half == Q(value['least_gap_for_half_penalty_mm_per_1000'])
    profiles = [origin]+[q for q in queries if q['query_id'] in vertices]
    return {'margins': 1, 'segments': len(value['segments']), 'queries': len(queries), 'profiles': len(profiles),
            'basis_attempts': n_attempts, 'basis_refusals': n_refusals, 'dual_support_rows': supports,
            'original_queries_reused': sum(q['basis']['origin']=='original' for q in queries),
            'source_prediction_checks': sum(q['profile']['source_checks'] for q in profiles),
            'bridge_checks': sum(q['profile']['bridge_checks'] for q in profiles)}


def run(pin, study_sha, result, p):
    specs, prior, manifest, ledger, blocks = record.source(p, lexical=True)
    assert all(result[k] == record.pack(v) for k, v in record.header(pin, p, manifest, ledger).items())
    source = record.old.ancestor('audit')
    parent_math = record.module('_rate_margin_math_audit', record.PARENT/'audit.py')
    parent = record.old.open_audit()
    spec = specs[record.POOLED]
    layout = source.layout_for(spec, blocks)
    assert record.pack(layout) == spec['layout'] == result['layout']
    summaries = [verify_case(case, p, spec, layout, blocks, prior, margin, source, parent_math, parent)
                 for case, margin in zip(result['cases'], p['margins'], strict=True)]
    counts = {key: sum(row[key] for row in summaries) for key in summaries[0]}
    assert counts == result['counts']
    return {'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': study_sha,
            'counts': counts, 'source_numeric_slots_reopened': sum(r['numeric_cells'] for r in manifest),
            'complete_nonnegative_gap_domain_checked': True,
            'new_solver_imported': False, 'physical_validation': False}
