"""Exact printed-schedule reconciliation and conditional order consistency."""
from fractions import Fraction as F


def schedule(data):
    rows, start = [], 0
    for j, (block, gamma, moment, cycles) in enumerate(data['rows'], 1):
        assert type(block) is int and block == j and type(cycles) is int and cycles > 0
        g, m = F(gamma), F(moment)
        assert 0 < g < 1 and m > 0
        rows.append((block, g, m, start, start + cycles))
        start += cycles
    assert len(rows) == 26 and start == data['printed_total_cycles'] == 110150
    return rows


def allowance(values):
    assert values
    maximum, maximum_i, drawdown, pair = values[0], 0, F(0), None
    for j, y in enumerate(values):
        if maximum - y > drawdown:
            drawdown, pair = maximum - y, [maximum_i, j]
        if y > maximum:
            maximum, maximum_i = y, j
    e = drawdown / 2
    path, current = [], values[0] - e
    for y in values:
        current = max(current, y - e)
        assert current <= y + e
        path.append(current)
    return e, pair, path


def clock_box(rows, plans):
    lo = hi = None
    for r in rows:
        _, _, _, start, end = plans[r[2] - 1]
        a, b = r[0] - end, r[0] - start - 1
        lo = a if lo is None else max(lo, a)
        hi = b if hi is None else min(hi, b)
    assert lo is not None
    return [lo, hi] if lo <= hi else None


def scope(name, rows):
    values = [r[3] for r in rows]
    e, pair, path = allowance(values)
    return {'scope': name, 'rows': len(rows), 'minimum_allowance_mm': str(e), 'critical_pair_indices': pair,
        'path_mm': list(map(str, path)), 'allowance_screens': [
            {'allowance_mm': str(b), 'feasible': b >= e} for b in [F(1, 40), F(1, 20), F(1, 10)]]}


def analyze(name, rows, plans):
    assert rows and all(len(r) == 6 for r in rows)
    groups = {p[0]: [r for r in rows if r[2] == p[0]] for p in plans}
    assert sum(map(len, groups.values())) == len(rows)
    slots = []
    for block, g, m, start, end in plans:
        group = groups[block]
        grid = {r[0] for r in group if start < r[0] <= end and r[0] % 10 == 0}
        slots.append({'record': name, 'block': block, 'planned_start_exclusive': start, 'planned_end_inclusive': end,
            'planned_cycles': end - start, 'gamma': str(g), 'Mmax_Nm': str(m), 'Mmin_Nm': str(m / 5),
            'nominal_energy_cards': [{'printed_Gc_J_m2': str(gc), 'Gmax_J_m2': str(g * gc), 'Gmin_J_m2': str(g * gc / 25)} for gc in [1359, 1360]],
            'observations': len(group), 'status': 'OBSERVED' if group else 'ABSENT_IN_ADMITTED_FILE',
            'first_source_N': group[0][0] if group else None, 'last_source_N': group[-1][0] if group else None,
            'gamma_mismatch_rows': sum(r[1] != g for r in group),
            'zero_offset_outside_rows': sum(not start < r[0] <= end for r in group),
            'off_nominal_grid_rows': sum(r[0] % 10 != 0 for r in group),
            'nominal_grid_points': (end - start) // 10, 'observed_grid_points': len(grid),
            'missing_nominal_grid_points': (end - start) // 10 - len(grid)})
    scopes = [scope(name + ':whole', rows)] + [scope(name + ':block:' + str(b), group) for b, group in groups.items() if group]
    transitions = [{'from_block': a[2], 'to_block': b[2], 'last_previous_N': a[0], 'first_next_N': b[0],
        'planned_boundary': plans[a[2] - 1][4], 'boundary_in_halfopen_observation_gap': a[0] <= plans[a[2] - 1][4] < b[0]}
        for a, b in zip(rows, rows[1:]) if a[2] != b[2]]
    return {'record': name, 'rows': len(rows), 'first_N': rows[0][0], 'last_N': rows[-1][0],
        'integer_cycle_offset_interval': clock_box(rows, plans), 'slots': slots, 'scopes': scopes,
        'transitions': transitions, 'source_consecutive_gap_counts': {str(d): sum(b[0] - a[0] == d for a, b in zip(rows, rows[1:])) for d in sorted({b[0] - a[0] for a, b in zip(rows, rows[1:])})}}
