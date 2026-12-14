"""Integer interval feasibility and complete finite load-functional optimization."""
from fractions import Fraction as F


def reach(boxes, lengths, delta, fixed_boundary=None, fixed_edge=None):
    assert type(delta) is int and delta >= 0 and len(boxes) == len(lengths) + 1
    boxes = [list(x) for x in boxes]
    if fixed_boundary is not None:
        j, value = fixed_boundary
        boxes[j] = [max(boxes[j][0], value), min(boxes[j][1], value)]
    edges = [[max(1, n - delta), n + delta] for n in lengths]
    if fixed_edge is not None:
        j, value = fixed_edge
        edges[j] = [max(edges[j][0], value), min(edges[j][1], value)]
    forward = []
    for j, (lo, hi) in enumerate(boxes):
        if j:
            lo = max(lo, forward[-1][0] + edges[j - 1][0])
            hi = min(hi, forward[-1][1] + edges[j - 1][1])
        if lo > hi or j and edges[j - 1][0] > edges[j - 1][1]:
            return {'feasible': False, 'failed_at': j, 'attempt_interval': [lo, hi], 'forward': forward}
        forward.append([lo, hi])
    path = [forward[-1][0]]
    for j in range(len(boxes) - 2, -1, -1):
        lo = max(forward[j][0], path[-1] - edges[j][1])
        hi = min(forward[j][1], path[-1] - edges[j][0])
        assert lo <= hi
        path.append(lo)
    path.reverse()
    return {'feasible': True, 'forward': forward, 'path': path}


def minimum(boxes, lengths):
    queries = {}
    def query(d):
        if d not in queries:
            queries[d] = reach(boxes, lengths, d)
        return queries[d]['feasible']
    if query(0):
        optimum = 0
    else:
        hi = max(max(abs(b - a - n) for a in boxes[j] for b in boxes[j + 1]) for j, n in enumerate(lengths))
        assert query(hi)
        lo = 0
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if query(mid):
                hi = mid
            else:
                lo = mid
        optimum = hi
    assert query(optimum)
    if optimum:
        assert not query(optimum - 1)
    return optimum, [{'delta_cycles': d, **{k: v for k, v in q.items() if k != 'path'}} for d, q in sorted(queries.items())]


def margins(boxes, lengths, delta):
    forward = reach(boxes, lengths, delta)['forward']
    reverse = [list(boxes[-1])]
    for j in range(len(boxes) - 2, -1, -1):
        lo = max(boxes[j][0], reverse[-1][0] - lengths[j] - delta)
        hi = min(boxes[j][1], reverse[-1][1] - max(1, lengths[j] - delta))
        assert lo <= hi
        reverse.append([lo, hi])
    reverse.reverse()
    marginal = [[max(a[0], b[0]), min(a[1], b[1])] for a, b in zip(forward, reverse)]
    return forward, reverse, marginal


def objective(gamma, first, last):
    weights = [(a - b) * 1000 for a, b in zip(gamma, gamma[1:])]
    constant = (gamma[-1] * last - gamma[0] * first) * 1000
    assert all(x.denominator == 1 for x in weights + [constant])
    return list(map(int, weights)), int(constant)


def functional(weights, constant, path):
    return str(F(constant + sum(w * x for w, x in zip(weights, path)), 1000))


def optimize(boxes, lengths, delta, weights, constant, caps):
    layers, states, edges = [], 0, 0
    for j, (lo, hi) in enumerate(boxes):
        layer = []
        for x in range(lo, hi + 1):
            if j == 0:
                row = [x, weights[j] * x, weights[j] * x, None, None]
            else:
                candidates = []
                for prev in layers[-1]:
                    if 0 < x - prev[0] and abs(x - prev[0] - lengths[j - 1]) <= delta:
                        edges += 1
                        if edges > caps['edges_per_record']:
                            return {'status': 'UNRESOLVED_EDGE_CAP', 'states': states, 'edges': edges}
                        candidates.append(prev)
                if not candidates:
                    continue
                a = min(candidates, key=lambda v: (v[1], v[0]))
                b = min(candidates, key=lambda v: (-v[2], v[0]))
                row = [x, weights[j] * x + a[1], weights[j] * x + b[2], a[0], b[0]]
            states += 1
            if states > caps['states_per_record']:
                return {'status': 'UNRESOLVED_STATE_CAP', 'states': states, 'edges': edges}
            layer.append(row)
        assert layer
        layers.append(layer)
    extrema = []
    for field, parent in [(1, 3), (2, 4)]:
        end = min(layers[-1], key=lambda v: ((v[field] if field == 1 else -v[field]), v[0]))
        score = end[field]
        path = [end[0]]
        for j in range(len(layers) - 1, 0, -1):
            end = next(v for v in layers[j - 1] if v[0] == end[parent])
            path.append(end[0])
        path.reverse()
        assert functional(weights, constant, path) == str(F(constant + score, 1000))
        extrema.append({'weighted_gamma_cycles': str(F(constant + score, 1000)), 'boundary_path': path})
    return {'status': 'EXACT', 'states': states, 'edges': edges, 'layers': layers, 'extrema': extrema}


def analyze(rows, plan, caps):
    blocks = sorted({r[2] for r in rows})
    assert blocks == list(range(1, len(blocks) + 1)) and len(blocks) >= 3
    groups = [[(i, r) for i, r in enumerate(rows) if r[2] == block] for block in blocks]
    gamma = [g[0][1][1] for g in groups]
    assert all(all(r[1] == gamma[j] for _, r in group) for j, group in enumerate(groups))
    assert gamma == [F(p[1]) for p in plan[:len(blocks)]]
    switches = [{'after_block': j + 1, 'lower_N': a[-1][1][0], 'upper_N': b[0][1][0] - 1,
        'lower_source_row': a[-1][0], 'upper_source_row': b[0][0]} for j, (a, b) in enumerate(zip(groups, groups[1:]))]
    boxes = [[s['lower_N'], s['upper_N']] for s in switches]
    assert all(a <= b for a, b in boxes)
    assert all(a[1] < b[0] for a, b in zip(boxes, boxes[1:]))
    lengths = [p[3] for p in plan[1:len(blocks) - 1]]
    delta, queries = minimum(boxes, lengths)
    forward, backward, marginal = margins(boxes, lengths, delta)
    boundaries = []
    for j, (lo, hi) in enumerate(marginal):
        boundaries.append({'after_block': j + 1, 'lower_N': lo, 'upper_N': hi,
            'endpoint_paths': [reach(boxes, lengths, delta, fixed_boundary=(j, x))['path'] for x in [lo, hi]]})
    first, last = rows[0][0], rows[-1][0]
    occupancy = []
    for j, block in enumerate(blocks):
        if j == 0:
            bounds = [marginal[0][0] - first, marginal[0][1] - first]
            paths = [reach(boxes, lengths, delta, fixed_boundary=(0, x))['path'] for x in marginal[0]]
        elif j == len(blocks) - 1:
            bounds = [last - marginal[-1][1], last - marginal[-1][0]]
            paths = [reach(boxes, lengths, delta, fixed_boundary=(len(boxes) - 1, x))['path'] for x in reversed(marginal[-1])]
        else:
            bounds = [max(1, lengths[j - 1] - delta, backward[j][0] - forward[j - 1][1]),
                min(lengths[j - 1] + delta, backward[j][1] - forward[j - 1][0])]
            paths = [reach(boxes, lengths, delta, fixed_edge=(j - 1, x))['path'] for x in bounds]
        occupancy.append({'block': block, 'partial_observed_window': j in [0, len(blocks) - 1],
            'nominal_full_duration': plan[j][3], 'observed_window_cycles_bounds': bounds, 'endpoint_paths': paths})
    weights, constant = objective(gamma, first, last)
    free = []
    for maximum in [False, True]:
        path = [hi if (w >= 0) == maximum else lo for (lo, hi), w in zip(boxes, weights)]
        free.append({'weighted_gamma_cycles': functional(weights, constant, path), 'boundary_path': path})
    optimized = optimize(boxes, lengths, delta, weights, constant, caps)
    return {'observed_window_open_closed': [first, last], 'observed_blocks': len(blocks), 'switch_boxes': switches,
        'internal_nominal_durations': lengths, 'minimum_internal_duration_deviation_cycles': delta,
        'feasibility_queries': queries, 'attaining_boundaries': reach(boxes, lengths, delta)['path'],
        'forward_intervals': forward, 'backward_intervals': backward, 'sharp_boundary_marginals': boundaries,
        'sharp_observed_window_occupancy': occupancy, 'functional_weights_int': weights, 'functional_constant_int': constant,
        'functional_denominator': 1000, 'free_label_box_extrema': free, 'minimum_budget_functional': optimized,
        'plan_slots': [{'block': p[0], 'nominal_duration_cycles': p[3],
            'status': ('OBSERVED_OUTER_PARTIAL' if p[0] in [1, len(blocks)] else 'OBSERVED_INTERNAL') if p[0] <= len(blocks) else 'ABSENT_IN_ADMITTED_FILE'} for p in plan],
        'physical_full_start_end_cycles': None, 'physical_delay_inferred': False, 'specimen_failure_created': False}
