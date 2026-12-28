"""Exact interval reachability for the two phase clocks."""

from fractions import Fraction as Q
from itertools import combinations, pairwise


START = (0, Q(0), Q(0), Q(0))
FINISH = (0, Q(1), Q(1), Q(1))


def identify(axis, index, segment):
    return f"{axis}:{index}:{segment}"


def phase_ticks(frames, first, last):
    result = []
    for specimen in (0, 1):
        cycles = [cycle for i, cycle, _ in frames if i == specimen][first:last]
        result.append(tuple(Q(c - cycles[0], cycles[-1] - cycles[0]) for c in cycles))
    return result


def edge_records(row):
    for axis in (0, 1):
        for i in range(1, len(row[axis]["source_frames"]) - 1):
            for j, entry in enumerate(row[axis]["segment_fits"][i]):
                yield identify(axis, i, j), axis, i, j, row[axis]["source_frames"][i], entry


def paths(ticks):
    nx, ny = (len(axis) - 2 for axis in ticks)
    for x_steps in combinations(range(nx + ny), nx):
        x_steps = set(x_steps)
        i = j = 0
        route = []
        for step in range(nx + ny):
            if step in x_steps:
                i += 1
                route.append(identify(0, i, j))
            else:
                j += 1
                route.append(identify(1, j, i))
        yield route


def boundaries(ticks, edges):
    result = {}
    for name, row in edges.items():
        if row["status"] != "interval":
            continue
        axis, i, j = map(int, name.split(":"))
        start, end = ticks[1 - axis][j:j + 2]
        lo, hi = [start + (end - start) * Q(u) for u in row["weights"]]
        result[name] = (axis, ticks[axis][i], lo, hi)
    return result


def point(edge, moving):
    axis, at, _, _ = edge
    return (at, moving) if axis == 0 else (moving, at)


def clamp_affine(bounds, left, right):
    a, b = bounds
    if min(left, right) >= 0:
        return bounds
    if max(left, right) < 0:
        return None
    zero = a - left * (b - a) / (right - left)
    return (zero, b) if left < 0 else (a, zero)


def advance(incoming, outgoing, rate):
    axis, fixed, lo, hi = incoming
    bounds = outgoing[2:]
    drop = lambda p: p[axis] - fixed
    tests = [drop]
    moving = 1 - axis
    if rate is None:
        tests.append(lambda p: p[moving] - lo)
    else:
        tests.append(lambda p: p[moving] - drop(p) / rate - lo)
        tests.append(lambda p: hi - p[moving] + rate * drop(p))
    for test in tests:
        bounds = clamp_affine(bounds, *(test(point(outgoing, t)) for t in bounds))
        if bounds is None:
            return None
    return (*outgoing[:2], *bounds)


def witness_on(reachable, rate):
    points = [(Q(1), Q(1))]
    for axis, fixed, lo, hi in reversed(reachable[:-1]):
        ahead = points[-1]
        step = ahead[axis] - fixed
        moving = ahead[1 - axis]
        hi = min(hi, moving if rate is None else moving - step / rate)
        if rate is not None:
            lo = max(lo, moving - rate * step)
        if lo > hi:
            raise ValueError("projected reachability must have a predecessor")
        points.append(point((axis, fixed, lo, hi), (lo + hi) / 2))
    return points[::-1]


def reach(ticks, edges, rate=None):
    for route in paths(ticks):
        if any(name not in edges for name in route):
            continue
        reached = [START]
        for edge in [*(edges[name] for name in route), FINISH]:
            section = advance(reached[-1], edge, rate)
            if section is None:
                break
            reached.append(section)
        else:
            return {"edges": route, "nodes": witness_on(reached, rate)}
    return None


def point_rate(x, y):
    if min(x, y) <= 0 or max(x, y) >= 1:
        return None
    return max(y / x, x / y, (1 - y) / (1 - x), (1 - x) / (1 - y))


def rate_lower(ticks, edges):
    gates = {}
    for axis in (0, 1):
        for i, fixed in enumerate(ticks[axis][1:-1], 1):
            key = identify(axis, i, "")
            rates = [point_rate(fixed, max(edge[2], min(fixed, edge[3])))
                     for name, edge in edges.items() if name.startswith(key)]
            gates[f"{axis}:{i}"] = min((value for value in rates if value is not None), default=None)
    if any(v is None for v in gates.values()):
        return gates, None
    return gates, max(gates.values())


def witness_rate(nodes):
    rate = Q(1)
    for (x0, y0), (x1, y1) in pairwise(nodes):
        dx, dy = x1 - x0, y1 - y0
        if dx or dy:
            rate = max(rate, dx / dy, dy / dx)
    return rate


def clock_fit(ticks, edges):
    gates, lower = rate_lower(ticks, edges)
    outcome = {"crossing_rate_lowers": gates, "rate_lower": lower, "rate_upper": None}
    if lower is None:
        return outcome | {"status": "no_finite_crossing"}
    witness = reach(ticks, edges, lower)
    if witness is not None:
        return outcome | {"status": "exact", "rate_upper": lower, "witness": witness}
    return outcome | {"status": "lower_unattained"}
