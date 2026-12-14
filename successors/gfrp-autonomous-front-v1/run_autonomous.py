"""Fit exact clock interleavings to the two GFRP crack-front records."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FORECAST = HERE.with_name("crack-front-forecast-v1")
BENCHMARK = HERE.with_name("benchmark-crack-front-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/crack-front-forecast-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"
PHASES = ("lower_load", "higher_load")

sys.path.insert(0, str(BENCHMARK))
from fronts import bind as admit, crop, digest, encoded, load, read, require


def claim(path, obj):
    with path.open("xb") as out:
        out.write(encoded(obj))


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["forecast_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned forecast receipt")
    evidence = load(RECEIPT)
    require(evidence["status"] == "PASS" and evidence["checks"]["successor_gitless_export"]["byte_identical_result"],
            "accepted forecast programme")
    forecast_freeze = FORECAST / "freeze.json"
    bench_freeze = BENCHMARK / "freeze.json"
    acquisition = BENCHMARK / "source/acquisition.json"
    files = {RECEIPT: pin, forecast_freeze: evidence["freeze"]["sha256"],
             FORECAST/"results/study.json": evidence["result"]["sha256"],
             bench_freeze: evidence["sources"]["benchmark_freeze_sha256"],
             BENCHMARK/"results/study.json": evidence["sources"]["benchmark_result_sha256"],
             acquisition: evidence["sources"]["acquisition_sha256"]}
    require(all(digest(p) == h for p,h in files.items()), "verified source and phase receipts")
    raw = load(acquisition)
    files.update({BENCHMARK / p: h for p,h in load(bench_freeze)["files_sha256"].items()})
    files.update({BENCHMARK / p: h for p,h in raw["metadata_sha256"].items()})
    files.update({BENCHMARK / row["path"]: row["sha256"] for row in raw["files"]})
    files[FORECAST/"protocol.json"] = load(forecast_freeze)["files_sha256"]["protocol.json"]
    for source, expected in files.items():
        require(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == expected, "confined pinned sources")
    prior = load(FORECAST / "protocol.json")
    require(prior["repeat_pair"] == plan["specimens"] and plan["phase_sizes"] == [prior["lower_load_checkpoints"], 4],
            "same repeats and load phases")
    names = ("README.md", "protocol.json", "run_autonomous.py", "audit_autonomous.py")
    frozen = {"study": plan["study"], "source_sha256": {str(p.relative_to(OWNER)): h for p,h in files.items()},
              "files_sha256": {n: digest(HERE/n) for n in names}}
    return plan, load(BENCHMARK / "protocol.json"), frozen


def read_frames(plan, source_plan, decoder=read):
    slots = admit(source_plan)
    metadata, profiles = [], []
    for i, specimen in enumerate(plan["specimens"]):
        ordered = sorted(slots[specimen].items())
        require(len(ordered) == sum(plan["phase_sizes"]), "complete repeat checkpoints")
        origin = ordered[0][0]
        for cycles, path in ordered:
            metadata.append((i, cycles, cycles-origin))
            profiles.append(decoder(path, False))
    return metadata, profiles


def phase_lists(sizes):
    total = sum(sizes)
    start = 0
    result = []
    for n in sizes:
        result.append((tuple(range(start, start+n)), tuple(range(total+start, total+start+n))))
        start += n
    return result


def interleave(left, right):
    if not left or not right:
        yield tuple((f,) for f in left+right)
        return
    for group, a, b in (((left[0],), left[1:], right), ((right[0],), left, right[1:]),
                        ((left[0], right[0]), left[1:], right[1:])):
        for suffix in interleave(a, b):
            yield (group, *suffix)


def constraints(order, frames):
    lower, upper = [], []
    for group in order:
        if len(group) == 2:
            a,b = group
            tied = frames[a][2], -frames[b][2], False
            lower.append(tied)
            upper.append(tied)
    for a,b in pairwise(group[0] for group in order):
        s,_,n = frames[a]
        t,_,m = frames[b]
        if s != t:
            if s == 0:
                lower.append((n, -m, True))
            else:
                upper.append((m, -n, True))
    return lower, upper


def clock_window(lower, upper, interval):
    lo, hi = interval
    lo_open = hi_open = False
    for (a,m,p), (b,n,q) in product(lower, upper):
        slope = m-n
        strict = p or q
        if not slope:
            if a > b or (a == b and strict):
                return None
            continue
        edge = Q(b-a, slope)
        if slope > 0:
            if edge < hi:
                hi, hi_open = edge, strict
            elif edge == hi:
                hi_open |= strict
        elif edge > lo:
            lo, lo_open = edge, strict
        elif edge == lo:
            lo_open |= strict
        if lo > hi or (lo == hi and (lo_open or hi_open)):
            return None
    k = (lo+hi)/2
    a = max((x+k*y for x,y,_ in lower), default=None)
    b = min((x+k*y for x,y,_ in upper), default=None)
    if a is None:
        d = Q(0) if b is None else b-1
    else:
        d = a+1 if b is None else (a+b)/2
    require(all(d > x+k*y if p else d >= x+k*y for x,y,p in lower)
            and all(d < x+k*y if q else d <= x+k*y for x,y,q in upper), "exact feasible clock")
    return k, d


def extrema(profiles, indices):
    matrix = {}
    checks = 0
    for i,j in combinations(indices, 2):
        a,b = profiles[i],profiles[j]
        grid = set(a.positions) | set(b.positions)
        values = [a.at(x)-b.at(x) for x in grid]
        matrix[i,j], matrix[j,i] = max(values), -min(values)
        checks += len(grid)
    matrix.update({(i,i): Q(0) for i in indices})
    return matrix, checks


def cost(order, maximum, mode):
    closed = Q(0)
    if mode == "local":
        strict = max(maximum[i,j] for late, group in enumerate(order) for j in group for old in order[:late] for i in old)
        closed = max(maximum[i,j] for group in order for i in group for j in group)
    else:
        shifts = []
        for group in order:
            rep = group[0]
            if any(maximum[rep,i] != -maximum[i,rep] for i in group):
                return None
            shifts.append([maximum[rep,i] for i in group])
        edges = [maximum[a[0], b[0]] for a,b in pairwise(order)]
        strict = max(sum(edges[i:j])+max(shifts[j])-min(shifts[i]) for i,j in combinations(range(len(order)), 2))
        closed = max(max(h)-min(h) for h in shifts)
    halfwidth = max(Q(0), closed, strict)/2
    return (halfwidth, strict == 2*halfwidth), strict


def optimize(plan, phase_orders, matrices):
    solutions = {}
    scopes = (("center", "local"), ("strip", "local"), ("strip", "translation"))
    for name, edges in plan["clock_multiplier_intervals"].items():
        window = tuple(map(Q, edges))
        scheduled = []
        for rows in phase_orders:
            available = []
            for order, (lo, hi) in rows:
                if (clock := clock_window(lo, hi, window)) is not None:
                    available.append((order, lo, hi, clock))
            scheduled.append(available)
        joint = []
        for a,b in product(*scheduled):
            if (clock := clock_window(a[1]+b[1], a[2]+b[2], window)) is not None:
                joint.append(((a[0], b[0]), clock))
        for scope, mode in scopes:
            entries = [[(order, clock, cost(order, matrices[scope][idx], mode)) for order, _, _, clock in rows]
                       for idx, rows in enumerate(scheduled)]
            lookup = [{order: result for order, _, result in rows} for rows in entries]
            for phase, rows in zip(PHASES, entries, strict=True):
                values = [(result[0], (order,), clock) for order, clock, result in rows if result is not None]
                rank, orders, clock = min(values)
                solutions[f"{scope}/{mode}/{name}/{phase}"] = (rank, orders, clock, len(rows), len(values))
            values = []
            for orders, clock in joint:
                a,b = (lookup[i][x] for i,x in enumerate(orders))
                if a is not None and b is not None:
                    values.append((max(a[0], b[0]), orders, clock))
            rank, orders, clock = min(values)
            solutions[f"{scope}/{mode}/{name}/shared"] = (rank, orders, clock, len(joint), len(values))
    return solutions


def readback(order, maximum, mode, profiles, radius, strict_max):
    gap = (2*radius-strict_max)/(len(order)+1)
    require(gap > 0, "strictly ordered witness has positive slack")
    last = None
    if mode == "translation":
        offsets = {}
        for group in order:
            rep = group[0]
            delta = [maximum[rep,i] for i in group]
            bound = -radius-min(delta)
            z = bound if last is None else max(bound, last[1]+maximum[last[0],rep]+gap)
            for i,h in zip(group, delta, strict=True):
                offsets[i] = z+h
            last = (rep,z)
        require(all(abs(v) <= radius for v in offsets.values()), "translation tolerance")
        for i,j in pairwise(order):
            require(maximum[i[0],j[0]]+offsets[i[0]]-offsets[j[0]] < 0, "strict translated shape order")
        return {"offsets_mm": {str(k): v for k,v in offsets.items()}, "order_slack_mm": gap}
    grid = sorted({x for group in order for i in group for x in profiles[i].positions})
    rows = []
    for group in order:
        vals = [tuple(profiles[i].at(x) for x in grid) for i in group]
        lower = tuple(max(col)-radius for col in zip(*vals, strict=True))
        values = lower if last is None else tuple(max(a,b+gap) for a,b in zip(lower, last, strict=True))
        require(all(abs(y-x) <= radius for row in vals for x,y in zip(row, values, strict=True)), "local tolerance")
        last = values
        rows.append(values)
    return {"source_knot_count": len(grid), "ordinates_sha256": sha256(encoded(rows)).hexdigest(), "order_slack_mm": gap}


def geometry(plan, profiles, phases):
    from fronts import Curve
    center = Q(plan["center_mm"])
    scopes = {"center": [Curve((center,), (v.at(center),)) for v in profiles],
              "strip": [crop(v, *map(Q, plan["strip_mm"])) for v in profiles]}
    tables, counts = {}, {}
    for scope, curves in scopes.items():
        values = [extrema(curves, a+b) for a,b in phases]
        tables[scope] = [v for v,_ in values]
        counts[scope] = sum(n for _,n in values)
    return scopes, tables, counts


def evaluate(plan, source, marker):
    frames, profiles = read_frames(plan, source)
    phases = phase_lists(plan["phase_sizes"])
    scopes, matrices, counts = geometry(plan, profiles, phases)
    orders = [[(order, constraints(order, frames)) for order in interleave(a,b)] for a,b in phases]
    solutions = optimize(plan, orders, matrices)
    records = {}
    for key, ((edge, opened), clock_orders, (k,d), clocks, eligible) in solutions.items():
        scope, mode, _, phase = key.split("/")
        radius = edge+Q(plan["strict_witness_increment_mm"]) if opened else edge
        indices = range(2) if phase == "shared" else [PHASES.index(phase)]
        witnesses = {}
        for idx, order in zip(indices, clock_orders, strict=True):
            _, strict = cost(order, matrices[scope][idx], mode)
            witnesses[PHASES[idx]] = {"order": order, **readback(order, matrices[scope][idx], mode, scopes[scope], radius, strict)}
        records[key] = {"radius_infimum_mm": edge, "attained_at_infimum": not opened, "witness_radius_mm": radius,
                        "clock_rate": k, "clock_offset_cycles": d, "clock_orders": clocks,
                        "orders_admitting_shape": eligible, "witnesses": witnesses}
    return marker | {"frames": frames, "source_rows_reopened": sum(len(v.positions) for v in profiles),
                     "geometry_knot_checks": counts, "cases": records}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, source, frozen = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh shared growth-law study")
        claim(FREEZE, frozen)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == frozen and digest(FREEZE) == args.freeze_sha256, "pinned shared growth-law freeze")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, evaluate(plan, source, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned shared growth-law study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(plan, source, marker)), "byte-identical growth-law replay")
        print(args.study_sha256)
    else:
        from audit_autonomous import verify
        sys.stdout.buffer.write(encoded(verify(plan, source, load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
