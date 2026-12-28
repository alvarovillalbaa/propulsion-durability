"""Audit the clock arrangement, spatial optima and attaining assignments."""

from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, groupby, pairwise, product

from checks import interpolate, reread
from run_autonomous import PHASES, cost, clock_window, encoded, phase_lists, read_frames, require


def order_at(frames, phase, k, shift):
    def time(i):
        s,_,n = frames[i]
        return n if s == 0 else k*n+shift

    points = sorted(phase[0]+phase[1], key=lambda i: (time(i), i))
    return tuple(tuple(group) for _, group in groupby(points, key=time))


def clock_orders(frames, phases, interval):
    lo, hi = interval
    lines = {(frames[a][2], -frames[b][2]) for left,right in phases for a,b in product(left, right)}
    events = {lo, hi}
    for (a,m), (b,n) in combinations(sorted(lines), 2):
        if m != n and lo < (k := Q(b-a,m-n)) < hi:
            events.add(k)
    knots = sorted(events)
    orders = set()
    for k in (*knots, *((a+b)/2 for a,b in pairwise(knots))):
        xs = sorted({a+m*k for a,m in lines})
        displacements = (xs[0]-1, *xs, *((a+b)/2 for a,b in pairwise(xs)), xs[-1]+1)
        for d in displacements:
            orders.add(tuple(order_at(frames, phase, k, d) for phase in phases))
    return orders


def prepare(plan, profiles, phases):
    span = tuple(map(Q, plan["strip_mm"]))
    center = Q(plan["center_mm"])
    out = {}
    for scope in ("center", "strip"):
        blocks = []
        for a,b in phases:
            indices = a+b
            grid = (center,) if scope == "center" else sorted(set(span) | {
                t for i in indices for t in profiles[i].positions if span[0] < t < span[1]})
            values = {i: interpolate(profiles[i], grid) for i in indices}
            diffs = {}
            for i,j in combinations(indices, 2):
                v = [x-y for x,y in zip(values[i], values[j], strict=True)]
                diffs[i,j], diffs[j,i] = max(v), -min(v)
            diffs.update({(i,i): Q(0) for i in indices})
            blocks.append((values, diffs))
        out[scope] = blocks
    return out


def prefix_optimum(order, diffs, mode):
    value = Q(0), False
    if mode == "local":
        for idx,g in enumerate(order):
            for i,j in product(g,g):
                value = max(value, (diffs[i,j]/2, False))
            for h in order[:idx]:
                value = max(value, (max(diffs[i,j] for i,j in product(h,g))/2, True))
        return value
    cumulative = Q(0)
    lowest = previous = None
    for group in order:
        current = group[0]
        if any(diffs[current,i]+diffs[i,current] for i in group):
            return None
        relative = [diffs[current,i] for i in group]
        if previous is not None:
            cumulative += diffs[previous,current]
            value = max(value, ((cumulative+max(relative)-lowest)/2, True))
        value = max(value, ((max(relative)-min(relative))/2, False))
        start = cumulative+min(relative)
        lowest = start if lowest is None else min(lowest, start)
        previous = current
    return value


def witness(w, e, readings, diffs, mode):
    order = tuple(tuple(g) for g in w["order"])
    gap = Q(w["order_slack_mm"])
    require(gap > 0, "strict positive witness slack")
    values = []
    if mode == "translation":
        offsets = {int(i): Q(v) for i,v in w["offsets_mm"].items()}
        require(offsets.keys() == {i for g in order for i in g} and all(abs(v) <= e for v in offsets.values()),
                "bounded rigid witness")
        for idx,g in enumerate(order):
            for i,j in product(g,g):
                require(diffs[i,j]+offsets[i]-offsets[j] == 0, "coincident time gives identical shape")
            for h in order[:idx]:
                for i,j in product(h,g):
                    require(diffs[i,j]+offsets[i]-offsets[j] < 0, "rigid witness in temporal order")
        return
    raw = [tuple(max(column)-e for column in zip(*(readings[i] for i in g), strict=True)) for g in order]
    for j,g in enumerate(order):
        row = tuple(max(x+(j-i)*gap for i,x in enumerate(column)) for column in zip(*raw[:j+1], strict=True))
        require(all(abs(a-b) <= e for i in g for a,b in zip(readings[i], row, strict=True)), "local witness holds at every knot")
        if values:
            require(all(a < b for a,b in zip(values[-1], row, strict=True)), "strict local witness order")
        values.append(row)
    require(len(values[0]) == w["source_knot_count"] and sha256(encoded(values)).hexdigest() == w["ordinates_sha256"],
            "same local witness across all affine pieces")


def controls():
    order = ((0,), (1,), (2,))
    values = ((1,0), (0,1), (0,0))
    diffs = {(i,j): Q(max(a-b for a,b in zip(x,y,strict=True))) for i,x in enumerate(values) for j,y in enumerate(values)}
    require(cost(order, diffs, "local")[0] == prefix_optimum(order, diffs, "local") == (Q(1,2), True), "pointwise strict infimum")
    require(cost(order, diffs, "translation")[0] == prefix_optimum(order, diffs, "translation") == (Q(1), True), "coherent chain accumulation")
    require(cost(((0,1),(2,)), diffs, "translation") is prefix_optimum(((0,1),(2,)), diffs, "translation") is None,
            "coincident nonparallel shapes refuse rigid fitting")
    require(clock_window([(0,-1,True)], [(0,-1,False)], (Q(1,2), Q(2))) is None, "strict and equality clock conflict")
    require(clock_window([(0,-1,False)], [(0,-1,False)], (Q(1),Q(1))) == (1,-1), "coincident clock allowed")
    return 5


def verify(plan, source, recorded):
    fixtures = controls()
    frames, profiles = read_frames(plan, source, reread)
    require(recorded["frames"] == [list(v) for v in frames]
            and recorded["source_rows_reopened"] == sum(len(v.positions) for v in profiles), "same independent specimen records")
    phases = phase_lists(plan["phase_sizes"])
    geometry = prepare(plan, profiles, phases)
    clocks = {}
    for key, edge in plan["clock_multiplier_intervals"].items():
        for phase in (*PHASES, "shared"):
            ids = (0,1) if phase == "shared" else (PHASES.index(phase),)
            clocks[key,phase] = (ids, clock_orders(frames, tuple(phases[i] for i in ids), tuple(map(Q,edge))))

    @lru_cache(maxsize=None)
    def shape(scope, mode, idx, order):
        return prefix_optimum(order, geometry[scope][idx][1], mode)

    checked = 0
    for key, saved in recorded["cases"].items():
        scope, mode, clock, phase = key.split("/")
        ids, schedules = clocks[clock,phase]
        scores = []
        for orders in schedules:
            values = [shape(scope,mode,i,order) for i,order in zip(ids, orders, strict=True)]
            if None not in values:
                scores.append(max(values))
        require(len(schedules) == saved["clock_orders"] and len(scores) == saved["orders_admitting_shape"], "complete distinct interleavings")
        edge, opened = min(scores)
        e, k, d = (Q(saved[name]) for name in ("witness_radius_mm", "clock_rate", "clock_offset_cycles"))
        lo, hi = map(Q, plan["clock_multiplier_intervals"][clock])
        require(lo <= k <= hi and edge == Q(saved["radius_infimum_mm"]) and opened != saved["attained_at_infimum"]
                and e == edge+Q(plan["strict_witness_increment_mm"])*opened, "exact independently optimized allowance")
        for i in ids:
            p = saved["witnesses"][PHASES[i]]
            require(p["order"] == [list(g) for g in order_at(frames, phases[i], k, d)], "same clock at every stage")
            witness(p, e, *geometry[scope][i], mode)
            checked += 1
    return {"status": "PASS", "controls": fixtures, "audited_cases": len(recorded["cases"]), "literal_witnesses": checked,
            "clock_arrangement_orders": sum(len(v) for _,v in clocks.values()),
            "source_rows_reopened": sum(len(v.positions) for v in profiles)}
