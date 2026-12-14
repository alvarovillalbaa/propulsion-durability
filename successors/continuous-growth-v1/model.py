"""Exact closed-gap continuity LP, basis reconstruction and continuous witnesses."""
from fractions import Fraction as F
import record


def layout(spec, all_blocks):
    selected = [b for b in all_blocks if b['record'] in spec['records']]
    keys = sorted({('all' if spec['sharing'] == 'shared' else b['record'], b['gamma']) for b in selected})
    lookup = {key: 'r'+str(i) for i, key in enumerate(keys)}
    groups = [{'variable': lookup[k], 'scope': k[0], 'gamma': str(k[1])} for k in keys]
    blocks = []
    for i, b in enumerate(all_blocks):
        if b not in selected:
            continue
        key = ('all' if spec['sharing'] == 'shared' else b['record'], b['gamma'])
        blocks.append({'block_id': b['block_id'], 'record': b['record'], 'block_number': b['block_number'],
            'variable': 'z'+str(i), 'rate_variable': lookup[key], 'gamma': str(b['gamma']),
            'origin_N': b['points'][0][1], 'first_y_mm': F(b['points'][0][2], 10000)})
    return {'variables': ['E']+[b['variable'] for b in blocks]+[g['variable'] for g in groups], 'groups': groups, 'blocks': blocks}


def row_list(spec, blocks, hulls):
    lay = layout(spec, blocks)
    items = {b['block_id']: b for b in blocks}
    rows = []
    def put(label, kind, ref, terms, bound):
        coeff = {}
        for name, value in terms:
            coeff[name] = coeff.get(name, F(0))+value
        rows.append({'row_id': label, 'kind': kind, **ref, 'coefficients': {k: v for k, v in coeff.items() if v}, 'bound': bound})
    for meta in lay['blocks']:
        b = items[meta['block_id']]
        points = {r[0]: r for r in b['points']}
        for index in sorted(hulls[b['block_id']]):
            _, n, y = points[index]
            x = F(n-meta['origin_N'], 1000)
            delta = F(y, 10000)-meta['first_y_mm']
            ref = {'block_id': b['block_id'], 'source_row': index}
            put('O:'+meta['variable']+':'+str(index)+':U', 'OBS_UPPER', ref,
                [(meta['variable'], F(1)), (meta['rate_variable'], x), ('E', F(-2))], delta)
            put('O:'+meta['variable']+':'+str(index)+':L', 'OBS_LOWER', ref,
                [(meta['variable'], F(-1)), (meta['rate_variable'], -x)], -delta)
    for record_name in spec['records']:
        local = [b for b in lay['blocks'] if b['record'] == record_name]
        for left, right in zip(local, local[1:]):
            last = items[left['block_id']]['points'][-1][1]
            first = right['origin_N']
            assert last < first and right['block_number'] == left['block_number']+1
            duration = F(last-left['origin_N'], 1000)
            gap = F(first-last, 1000)
            delta = right['first_y_mm']-left['first_y_mm']
            low, high = sorted([left, right], key=lambda b: F(b['gamma']))
            ref = {'left_block': left['block_id'], 'right_block': right['block_id']}
            put('G:'+left['variable']+':U', 'BRIDGE_UPPER', ref,
                [(right['variable'], F(1)), (left['variable'], F(-1)), (left['rate_variable'], -duration), (high['rate_variable'], -gap)], -delta)
            put('G:'+left['variable']+':L', 'BRIDGE_LOWER', ref,
                [(left['variable'], F(1)), (right['variable'], F(-1)), (left['rate_variable'], duration), (low['rate_variable'], gap)], delta)
    for a, b in zip(lay['groups'], lay['groups'][1:]):
        if a['scope'] == b['scope']:
            put('R:'+a['scope']+':'+a['gamma']+':'+b['gamma'], 'RATE_ORDER',
                {'scope': a['scope'], 'lower_gamma': a['gamma'], 'upper_gamma': b['gamma']},
                [(a['variable'], F(1)), (b['variable'], F(-1))], F(0))
    assert len({r['row_id'] for r in rows}) == len(rows)
    return lay, rows


def solve(matrix, rhs):
    n = len(rhs)
    assert len(matrix) == n and all(len(r) == n for r in matrix)
    a = [list(row)+[value] for row, value in zip(matrix, rhs)]
    for k in range(n):
        pivot = next((i for i in range(k, n) if a[i][k]), None)
        assert pivot is not None, 'singular exact basis'
        a[k], a[pivot] = a[pivot], a[k]
        q = a[k][k]
        a[k] = [v/q for v in a[k]]
        for i in range(n):
            if i == k or not a[i][k]:
                continue
            q = a[i][k]
            a[i] = [v-q*w for v, w in zip(a[i], a[k])]
    return [r[-1] for r in a]


def reconstruct(lay, rows, proposal):
    variables = lay['variables']
    by_id = {r['row_id']: r for r in rows}
    chosen = [by_id[n] for n in proposal['active_row_ids']]
    columns = proposal['basic_variable_ids']
    assert len(chosen) == len(columns) and len(set(columns)) == len(columns)
    assert all(n in variables for n in columns)
    G = [[r['coefficients'].get(n, F(0)) for n in columns] for r in chosen]
    xb = solve(G, [r['bound'] for r in chosen])
    y = solve(list(map(list, zip(*G))), [F(-1) if n == 'E' else F(0) for n in columns]) if columns else []
    x = dict.fromkeys(variables, F(0))
    x.update(zip(columns, xb))
    dual = [{**r, 'weight': weight} for r, weight in zip(chosen, y) if weight]
    validate(lay, rows, x, dual)
    return x, dual


def validate(lay, rows, x, dual):
    variables = lay['variables']
    assert set(x) == set(variables) and min(x.values()) >= 0
    assert all(sum(v*x[n] for n, v in r['coefficients'].items()) <= r['bound'] for r in rows), 'exact primal infeasible'
    assert all(r['weight'] >= 0 for r in dual), 'exact dual sign'
    for n in variables:
        assert sum(r['weight']*r['coefficients'].get(n, F(0)) for r in dual) >= (F(-1) if n == 'E' else F(0)), 'exact dual stationarity'
    assert -sum(r['weight']*r['bound'] for r in dual) == x['E'], 'exact primal/dual gap'


def witness(spec, lay, x, blocks):
    rates = {g['variable']: x[g['variable']]/1000 for g in lay['groups']}
    items = {b['block_id']: b for b in blocks}
    block_rows, bridges = [], []
    tape = record.hashlib.sha256()
    checks = 0
    for m in lay['blocks']:
        b = items[m['block_id']]
        beta = x[m['variable']]+F(m['first_y_mm'])-x['E']
        rate = rates[m['rate_variable']]
        residuals = []
        for index, n, y in b['points']:
            predicted = beta+rate*(n-m['origin_N'])
            residual = predicted-F(y, 10000)
            assert abs(residual) <= x['E']
            residuals.append((abs(residual), index))
            tape.update(record.encoded({'record': b['record'], 'source_row': index, 'N': n, 'prediction': predicted, 'residual': residual}))
            checks += 1
        maximum, index = max(residuals, key=lambda q: (q[0], -q[1]))
        block_rows.append({'block_id': b['block_id'], 'rate_variable': m['rate_variable'], 'origin_N': m['origin_N'],
            'intercept_mm': beta, 'rate_mm_cycle': rate, 'maximum_residual_mm': maximum, 'worst_source_row': index})
    by_block = {b['block_id']: b for b in block_rows}
    for record_name in spec['records']:
        local = [b for b in lay['blocks'] if b['record'] == record_name]
        for l, r in zip(local, local[1:]):
            left, right = by_block[l['block_id']], by_block[r['block_id']]
            Nl, Nr = items[l['block_id']]['points'][-1][1], r['origin_N']
            vl, vr = left['rate_mm_cycle'], right['rate_mm_cycle']
            Yl = left['intercept_mm']+vl*(Nl-l['origin_N'])
            Yr = right['intercept_mm']
            tau = F(Nl+Nr, 2) if vl == vr else Nl+(Yr-Yl-vr*(Nr-Nl))/(vl-vr)
            assert Nl <= tau <= Nr
            if vl == vr:
                assert Yr-Yl == vl*(Nr-Nl)
            value = Yl+vl*(tau-Nl)
            assert value == Yr-vr*(Nr-tau)
            bridges.append({'left_block': l['block_id'], 'right_block': r['block_id'], 'gap_lower_N': Nl, 'gap_upper_N': Nr,
                'chosen_switch_N': tau, 'coordinate_at_switch_mm': value, 'equal_rates_any_switch': vl == vr,
                'physical_switch_identified': False})
    return {'rates_mm_cycle': rates, 'blocks': block_rows, 'bridges': bridges,
        'source_point_checks': checks, 'prediction_stream_sha256': tape.hexdigest()}
