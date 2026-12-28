"""Independent all-pair cones, integer graph and reverse optimization audit."""
import argparse
from fractions import Fraction as F
import json
import re
import record


def parse(raw):
    lines = raw.decode('ascii').splitlines()
    assert len(lines[0].split(';')) == 7
    result, seen, current = [], set(), None
    for line in lines[1:]:
        if not line.strip():
            continue
        tokens = line.split()
        assert len(tokens) == 6 and all(re.fullmatch(r'[+-]?\d+(?:\.\d+)?', t) for t in tokens)
        q = tuple(F(t) for t in tokens)
        assert q[0].denominator == q[2].denominator == 1
        n, b = int(q[0]), int(q[2])
        assert b > 0 and (not result or n > result[-1][0])
        if b != current:
            assert b not in seen
            seen.add(b)
            current = b
        result.append((n, q[1], b, *q[3:]))
    return result


def pair_oracle(boxes, nominal_positions):
    lo = [b[0] - p for b, p in zip(boxes, nominal_positions)]
    hi = [b[1] - p for b, p in zip(boxes, nominal_positions)]
    need, critical = 0, None
    for i in range(len(boxes)):
        for j in range(len(boxes)):
            if i == j:
                continue
            distance = abs(i - j)
            required = max(0, -(-(lo[i] - hi[j]) // distance))
            if required > need:
                need, critical = required, [i, j, lo[i] - hi[j], distance]
    minimum = [max(x - need * abs(i - j) for i, x in enumerate(lo)) + p for j, p in enumerate(nominal_positions)]
    maximum = [min(x + need * abs(i - j) for i, x in enumerate(hi)) + p for j, p in enumerate(nominal_positions)]
    assert all(a <= b for a, b in zip(minimum, maximum))
    return need, critical, list(map(list, zip(minimum, maximum)))


def path_ok(path, boxes, lengths, delta=None):
    assert len(path) == len(boxes) and all(type(x) is int for x in path), 'complete integer boundary path'
    assert all(lo <= x <= hi for x, (lo, hi) in zip(path, boxes)), 'source switch boxes'
    assert all(b > a for a, b in zip(path, path[1:])), 'strict block order'
    if delta is not None:
        assert all(abs(b - a - n) <= delta for a, b, n in zip(path, path[1:], lengths)), 'duration budget'


def reverse_graph(boxes, lengths, delta, weights):
    layers, edges = [None] * len(boxes), 0
    for j in range(len(boxes) - 1, -1, -1):
        layer = {}
        for x in range(boxes[j][0], boxes[j][1] + 1):
            cost = weights[j] * x
            if j == len(boxes) - 1:
                layer[x] = [cost, cost]
            else:
                children = [v for y, v in layers[j + 1].items() if 0 < y - x and abs(y - x - lengths[j]) <= delta]
                edges += len(children)
                if children:
                    layer[x] = [cost + min(v[0] for v in children), cost + max(v[1] for v in children)]
        layers[j] = layer
    return layers, edges


def verify(d):
    assert set(d) == {'version', 'records', 'source_rows', 'source_numeric_cells', 'plan_sha256', 'limits'}, 'report shape'
    assert d['version'] == record.VERSION and d['source_rows'] == 16777 and d['source_numeric_cells'] == 100662
    assert d['limits'] == {'physical_validation': False, 'physical_delays_identified': False, 'native_admission': False,
        'full_first_last_block_durations_identified': False, 'piecewise_constant_actual_load_verified': False,
        'fatigue_damage_or_life_inferred': False, 'new_specimen_failure_labels': 0}, 'scientific boundary'
    pp = record.OWNER / 'successors/delamination-methods-v1/schedule.json'
    assert d['plan_sha256'] == record.sha(pp)
    plan = record.load(pp)['rows']
    counts = {'source_rows': 0, 'source_numeric_cells': 0, 'observed_blocks': 0, 'switches': 0, 'internal_duration_roles': 0,
        'plan_slots': 0, 'absent_slots': 0, 'boundary_path_roles': 0, 'boundary_path_coordinates': 0,
        'optimization_states': 0, 'optimization_prefix_edges': 0, 'optimization_reverse_edges': 0,
        'optimal_functionals': 0, 'unresolved_functionals': 0, 'minimum_pair_inequalities': 0}
    summaries = []
    assert len(d['records']) == 2
    for name, r in zip(['ExpDataT11B05DEM01.txt', 'ExpDataT12B02DEM02.txt'], d['records'], strict=True):
        assert r['record'] == name
        source = record.OWNER / 'successors/delamination-block-v1/source' / name
        rows = parse(source.read_bytes())
        assert r['source_sha256'] == record.sha(source) and r['numeric_sha256'] == record.numeric_digest(rows), 'all six source cells'
        assert r['rows'] == len(rows)
        m = max(x[2] for x in rows)
        assert sorted({x[2] for x in rows}) == list(range(1, m + 1))
        groups = [[(i, row) for i, row in enumerate(rows) if row[2] == b] for b in range(1, m + 1)]
        switches = [{'after_block': b, 'lower_N': groups[b - 1][-1][1][0], 'upper_N': groups[b][0][1][0] - 1,
            'lower_source_row': groups[b - 1][-1][0], 'upper_source_row': groups[b][0][0]} for b in range(1, m)]
        assert r['switch_boxes'] == switches and r['observed_blocks'] == m
        boxes = [[s['lower_N'], s['upper_N']] for s in switches]
        lengths = [p[3] for p in plan[1:m - 1]]
        assert r['internal_nominal_durations'] == lengths
        positions, total = [], 0
        for p in plan[:m - 1]:
            total += p[3]
            positions.append(total)
        delta, critical, margins = pair_oracle(boxes, positions)
        assert r['minimum_internal_duration_deviation_cycles'] == delta, 'exact minimum budget'
        counts['minimum_pair_inequalities'] += len(boxes) * (len(boxes) - 1)
        def check(path, budget=delta):
            path_ok(path, boxes, lengths, budget)
            counts['boundary_path_roles'] += 1
            counts['boundary_path_coordinates'] += len(path)
        check(r['attaining_boundaries'])
        queries = r['feasibility_queries']
        assert len({q['delta_cycles'] for q in queries}) == len(queries)
        assert delta in [q['delta_cycles'] for q in queries] and (not delta or delta - 1 in [q['delta_cycles'] for q in queries])
        for q in queries:
            test = q['delta_cycles']
            assert type(test) is int and test >= 0 and q['feasible'] == (test >= delta), 'whole feasibility search'
            expected, failed = [], None
            for j, (a, b) in enumerate(boxes):
                if j:
                    a = max(a, expected[-1][0] + max(1, lengths[j - 1] - test))
                    b = min(b, expected[-1][1] + lengths[j - 1] + test)
                if a > b:
                    failed = (j, [a, b])
                    break
                expected.append([a, b])
            assert q['forward'] == expected
            if failed:
                assert q['failed_at'] == failed[0] and q['attempt_interval'] == failed[1]
        fwd, back = r['forward_intervals'], r['backward_intervals']
        assert len(fwd) == len(back) == len(boxes)
        # Independent graph supports below verify interval endpoints and tightness.
        gamma = [F(plan[j][1]) for j in range(m)]
        assert all(all(x[1] == gamma[j] for _, x in group) for j, group in enumerate(groups))
        first, last = rows[0][0], rows[-1][0]
        assert r['observed_window_open_closed'] == [first, last]
        weights = [int((gamma[j] - gamma[j + 1]) * 1000) for j in range(m - 1)]
        constant = int((gamma[-1] * last - gamma[0] * first) * 1000)
        assert r['functional_weights_int'] == weights and r['functional_constant_int'] == constant and r['functional_denominator'] == 1000
        def value(path):
            points = [first, *path, last]
            return sum(g * (b - a) for g, a, b in zip(gamma, points, points[1:]))
        free = r['free_label_box_extrema']
        free_values = []
        for upper, obj in zip([False, True], free, strict=True):
            path = obj['boundary_path']
            check(path, None)
            bound = F(constant + sum(w * (hi if (w > 0) == upper else lo) for (lo, hi), w in zip(boxes, weights)), 1000)
            assert F(obj['weighted_gamma_cycles']) == value(path) == bound, 'free-box exact affine optimum'
            free_values.append(str(bound))
        optimized = r['minimum_budget_functional']
        assert optimized['status'] == 'EXACT', 'unresolved optimization must not be certified'
        suffix, reverse_edges = reverse_graph(boxes, lengths, delta, weights)
        layers = optimized['layers']
        assert len(layers) == len(boxes)
        prefix, prefix_edges = [], 0
        for j, layer in enumerate(layers):
            actual = {v[0]: v for v in layer}
            assert len(actual) == len(layer)
            expected_nodes = {}
            for x in range(boxes[j][0], boxes[j][1] + 1):
                if j == 0:
                    expected_nodes[x] = [x, weights[j] * x, weights[j] * x, None, None]
                else:
                    possible = [v for y, v in prefix[-1].items() if abs(x - y - lengths[j - 1]) <= delta and y < x]
                    prefix_edges += len(possible)
                    if possible:
                        low = min(possible, key=lambda v: (v[1], v[0]))
                        high = min(possible, key=lambda v: (-v[2], v[0]))
                        expected_nodes[x] = [x, low[1] + weights[j] * x, high[2] + weights[j] * x, low[0], high[0]]
            assert actual == expected_nodes, 'complete Bellman table and predecessors'
            prefix.append(actual)
            assert fwd[j] == [min(actual), max(actual)] and back[j] == [min(suffix[j]), max(suffix[j])]
            viable = set(actual) & set(suffix[j])
            assert margins[j] == [min(viable), max(viable)], 'cone/graph marginal agreement'
        states = sum(map(len, prefix))
        assert optimized['states'] == states and optimized['edges'] == prefix_edges
        counts['optimization_states'] += states
        counts['optimization_prefix_edges'] += prefix_edges
        counts['optimization_reverse_edges'] += reverse_edges
        expected_extrema = [F(constant + min(v[0] for v in suffix[0].values()), 1000), F(constant + max(v[1] for v in suffix[0].values()), 1000)]
        for obj, bound in zip(optimized['extrema'], expected_extrema, strict=True):
            check(obj['boundary_path'])
            assert F(obj['weighted_gamma_cycles']) == value(obj['boundary_path']) == bound, 'reverse optimization and attainment'
        assert len(r['sharp_boundary_marginals']) == len(boxes)
        for j, (obj, interval) in enumerate(zip(r['sharp_boundary_marginals'], margins)):
            assert obj['after_block'] == j + 1 and [obj['lower_N'], obj['upper_N']] == interval
            assert len(obj['endpoint_paths']) == 2
            for path, endpoint in zip(obj['endpoint_paths'], interval):
                check(path)
                assert path[j] == endpoint, 'marginal endpoint attained'
        assert len(r['sharp_observed_window_occupancy']) == m
        for j, obj in enumerate(r['sharp_observed_window_occupancy']):
            assert obj['block'] == j + 1 and obj['nominal_full_duration'] == plan[j][3]
            assert obj['partial_observed_window'] == (j in [0, m - 1])
            if j == 0:
                intervals = [min(prefix[0].keys() & suffix[0].keys()) - first, max(prefix[0].keys() & suffix[0].keys()) - first]
            elif j == m - 1:
                possible = prefix[-1].keys() & suffix[-1].keys()
                intervals = [last - max(possible), last - min(possible)]
            else:
                possible = [b - a for a in prefix[j - 1] for b in suffix[j] if a < b and abs(b - a - lengths[j - 1]) <= delta]
                intervals = [min(possible), max(possible)]
            assert obj['observed_window_cycles_bounds'] == intervals and len(obj['endpoint_paths']) == 2, 'sharp occupancy'
            for path, endpoint in zip(obj['endpoint_paths'], intervals):
                check(path)
                assert ([*path, last][j] - [first, *path][j]) == endpoint, 'occupancy endpoint attained'
        expected_slots = [{'block': p[0], 'nominal_duration_cycles': p[3], 'status': ('OBSERVED_OUTER_PARTIAL' if p[0] in [1, m] else 'OBSERVED_INTERNAL') if p[0] <= m else 'ABSENT_IN_ADMITTED_FILE'} for p in plan]
        assert r['plan_slots'] == expected_slots
        assert r['physical_full_start_end_cycles'] is None and r['physical_delay_inferred'] is False and r['specimen_failure_created'] is False
        counts['source_rows'] += len(rows)
        counts['source_numeric_cells'] += len(rows) * 6
        counts['observed_blocks'] += m
        counts['switches'] += m - 1
        counts['internal_duration_roles'] += m - 2
        counts['plan_slots'] += len(plan)
        counts['absent_slots'] += len(plan) - m
        counts['optimal_functionals'] += 2
        summaries.append({'record': name, 'minimum_internal_duration_deviation_cycles': delta,
            'critical_pair': critical, 'free_weighted_gamma_cycles_bounds': free_values,
            'minimum_budget_weighted_gamma_cycles_bounds': list(map(str, expected_extrema)),
            'observed_window_cycles': last - first, 'unknown_outer_full_durations': 2,
            'optimization_states': states, 'optimization_prefix_edges': prefix_edges})
    assert counts['source_rows'] == 16777 and counts['switches'] == 44 and counts['internal_duration_roles'] == 42
    return {'status': 'PASS', 'version': record.VERSION, 'counts': counts, 'records': summaries,
        'primary_kernel_or_study_imported': False, 'independent_physical_source_review': False,
        'physical_delays_or_damage_identified': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256', required=True)
    p.add_argument('--audit-sha256')
    a = p.parse_args()
    record.checked(a.freeze_sha256)
    path = record.HERE / 'results/study.json'
    assert record.sha(path) == a.study_sha256
    result = verify(record.load(path))
    result['study_sha256'] = a.study_sha256
    target = record.HERE / 'results/audit.json'
    if a.mode == 'capture':
        record.write(target, result)
    else:
        assert record.sha(target) == a.audit_sha256 and target.read_bytes() == record.encoded(result), 'exact audit replay'
    print(json.dumps({'status': 'PASS', 'audit_sha256': record.sha(target), 'counts': result['counts']}))
