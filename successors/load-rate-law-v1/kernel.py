"""Exact convex hull/envelope optimizer for blockwise affine rate families."""
from fractions import Fraction as F
import record
import sources


def cross(a, b, c):
    return (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])


def hull(points):
    assert len(points) >= 2 and all(a[1] < b[1] for a, b in zip(points, points[1:]))
    lo, hi = [], []
    for p in points:
        while len(lo) > 1 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(points):
        while len(hi) > 1 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return [p[0] for p in lo[:-1] + hi[:-1]]


def constraints(block, vertices):
    by_index = {r[0]: r for r in block['points']}
    points = sorted((by_index[i] for i in vertices), key=lambda p: p[1])
    return [{'block_id': block['block_id'], 'first_row': a[0], 'last_row': b[0],
        'dx': b[1] - a[1], 'dy': b[2] - a[2]} for j, a in enumerate(points) for b in points[j + 1:]]


def source_ref(pair, group):
    return {'group_id': group, **{k: pair[k] for k in ['block_id', 'first_row', 'last_row']}}


def envelope(lines):
    # Increasing slopes; the last line eventually dominates toward +infinity.
    selected = {}
    for line in lines:
        m, b, ref = line
        if m not in selected or b > selected[m][1]:
            selected[m] = line
    result, starts = [], []
    for line in sorted(selected.values(), key=lambda p: p[0]):
        while result:
            x = (result[-1][1] - line[1]) / (line[0] - result[-1][0])
            if len(result) == 1 or x > starts[-1]:
                break
            result.pop()
            starts.pop()
        starts.append(x if result else None)
        result.append(line)
    return list(zip(starts, result))


def active(env, x):
    result = env[0][1]
    for start, line in env[1:]:
        if start > x:
            break
        result = line
    return result


def root(lower_lines, negative_upper_lines):
    low, high = envelope(lower_lines), envelope(negative_upper_lines)
    cuts = sorted({F(0)} | {x for x, _ in low + high if x is not None and x > 0})
    for j, left in enumerate(cuts):
        a, b = active(low, left), active(high, left)
        slope, offset = a[0] + b[0], a[1] + b[1]
        assert slope < 0
        if slope * left + offset <= 0:
            assert left == 0, 'a previous segment must have closed the root'
            return F(0), None, None
        x = -offset / slope
        if j == len(cuts) - 1 or x <= cuts[j + 1]:
            return x, a[2], b[2]
    raise AssertionError('finite monotone envelope root')


def fit(block, rate, allowance, group_id):
    origin = block['points'][0][1]
    values = [(F(y) - rate * (n - origin), i) for i, n, y in block['points']]
    lo, li = min(values, key=lambda p: p[0])
    hi, ui = max(values, key=lambda p: p[0])
    beta = (lo + hi) / 2
    error, worst = max(((abs(v - beta), i) for v, i in values), key=lambda p: p[0])
    assert error <= allowance
    return {'block_id': block['block_id'], 'group_id': group_id, 'origin_N': origin,
        'intercept_mm': beta / 10000, 'intercept_interval_mm': [(hi - allowance) / 10000, (lo + allowance) / 10000],
        'minimum_shifted_source_row': li, 'maximum_shifted_source_row': ui, 'maximum_residual_mm': error / 10000,
        'worst_source_row': worst, 'source_points': len(values)}


def analyze(spec, blocks, pair_cache, budgets):
    groups, order = sources.grouping(spec, blocks)
    pairs = {g['group_id']: [p for bid in g['block_ids'] for p in pair_cache[bid]] for g in groups}
    assert all(pairs.values()), 'singleton scopes have no finite slope upper'
    before = {(a, b) for a, b in order}
    E, critical = F(0), {'kind': 'ZERO_LOWER', 'lower_source': None, 'upper_source': None, 'required_adjustment_mm': F(0)}
    for h in groups:
        target = h['group_id']
        lower = [(F(0), F(0), None)]
        for g in groups:
            if (g['group_id'], target) in before:
                lower += [(-F(2, p['dx']), F(p['dy'], p['dx']), source_ref(p, g['group_id'])) for p in pairs[g['group_id']]]
        negative_upper = [(-F(2, p['dx']), -F(p['dy'], p['dx']), source_ref(p, target)) for p in pairs[target]]
        required, lower_ref, upper_ref = root(lower, negative_upper)
        if required > E:
            E = required
            critical = {'kind': 'ORDERED_PAIR' if lower_ref else 'UPPER_NONNEGATIVE', 'lower_source': lower_ref,
                'upper_source': upper_ref, 'required_adjustment_mm': E / 10000}
    rates = []
    for g in groups:
        gid = g['group_id']
        lows = [(F(0), None)]
        uppers = []
        for h in groups:
            hid = h['group_id']
            if (hid, gid) in before:
                lows += [(F(p['dy'] - 2 * E, p['dx']), source_ref(p, hid)) for p in pairs[hid]]
            if (gid, hid) in before:
                uppers += [(F(p['dy'] + 2 * E, p['dx']), source_ref(p, hid)) for p in pairs[hid]]
        small, small_ref = max(lows, key=lambda p: p[0])
        large, large_ref = min(uppers, key=lambda p: p[0])
        assert 0 <= small <= large
        rates.append({'group_id': gid, 'minimum_rate_mm_cycle': small / 10000, 'maximum_rate_mm_cycle': large / 10000,
            'minimum_support': small_ref, 'maximum_support': large_ref})
    mapping = {b: g['group_id'] for g in groups for b in g['block_ids']}
    witnesses = []
    for label, key in [('least', 'minimum_rate_mm_cycle'), ('greatest', 'maximum_rate_mm_cycle')]:
        vector = {r['group_id']: r[key] * 10000 for r in rates}
        assert all(vector[a] <= vector[b] for a, b in order)
        witnesses.append({'kind': label, 'rates_mm_cycle': {g: v / 10000 for g, v in vector.items()},
            'blocks': [fit(b, vector[mapping[b['block_id']]], E, mapping[b['block_id']]) for b in blocks]})
    return {**spec, 'groups': groups, 'order': order, 'minimum_adjustment_mm': E / 10000, 'critical_lower_bound': critical,
        'rate_marginals': rates, 'witnesses': witnesses,
        'source_row_roles': sum(len(b['points']) for b in blocks),
        'screens': [{'allowance_mm': text, 'compatible': E / 10000 <= F(text)} for text in budgets],
        'physical_material_law_identified': False, 'continuity_between_blocks_enforced': False}
