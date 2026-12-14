"""Minimize GFRP front translation with a static relative tilt."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations, pairwise, product
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-autonomous-front-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-autonomous-front-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_autonomous as prior
from run_autonomous import PHASES, claim, clock_window, constraints, crop, digest, encoded, interleave, load, phase_lists, require


class Envelope(NamedTuple):
    lines: tuple
    knots: tuple

    def support(self, h):
        return self.lines[bisect_right(self.knots, h)]

    def at(self, h):
        m,b = self.support(h)
        return m*h+b


def envelope(lines):
    best = {}
    for m,b in lines:
        if m not in best or b > best[m]:
            best[m] = b
    hull, knots = [], []
    for m,b in sorted(best.items()):
        while hull:
            n,c = hull[-1]
            left = Q(c-b, m-n)
            if not knots or left > knots[-1]:
                break
            hull.pop()
            knots.pop()
        if hull:
            knots.append(left)
        hull.append((m,b))
    return Envelope(tuple(hull), tuple(knots))


def sum_envelopes(x, y):
    def add(a,b):
        return a[0]+b[0], a[1]+b[1]

    knots = sorted(set(x.knots) | set(y.knots))
    return envelope([add(x.lines[0], y.lines[0]), *(add(x.support(h), y.support(h)) for h in knots)])


def bound_minimum(curve, limit):
    slopes = [m for m,_ in curve.lines]
    require(slopes[0] < 0 < slopes[-1], "each possible chronology has two-sided tilt growth")
    crossing = next(i for i,m in enumerate(slopes) if m >= 0)
    a = curve.knots[crossing-1]
    b = curve.knots[crossing] if slopes[crossing] == 0 else a
    h = min(max(Q(0), a), b)
    if limit is not None:
        h = min(max(h, -limit), limit)
    return h, curve.at(h)


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned autonomous-front receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"],
            "accepted autonomous-front predecessor")
    files = {OWNER / name: h for name,h in proof["files_sha256"].items()} | {RECEIPT: pin}
    for source, expected in files.items():
        require(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == expected, "confined pinned sources")
    old, source, frozen = prior.bind()
    require(load(prior.FREEZE) == frozen and digest(prior.FREEZE) == proof["freeze_sha256"]
            and digest(prior.STUDY) == proof["study_sha256"], "retained uncorrected growth-law results")
    require([plan["tilt_anchor_mm"]-plan["tilt_lever_arm_mm"], plan["tilt_anchor_mm"]+plan["tilt_lever_arm_mm"]] == old["strip_mm"],
            "tilt amplitudes defined at the two inherited endpoints")
    names = ("README.md", "protocol.json", "run_autonomous_tilt.py", "audit_autonomous_tilt.py")
    freeze = {"study": plan["study"], "source_sha256": {str(p.relative_to(OWNER)): h for p,h in files.items()},
              "files_sha256": {n: digest(HERE/n) for n in names}}
    return plan, old, source, load(prior.STUDY), freeze


def geometry(plan, frames, profiles, phases):
    anchor, lever = map(Q, (plan["tilt_anchor_mm"], plan["tilt_lever_arm_mm"]))
    curves = [crop(p, anchor-lever, anchor+lever) for p in profiles]
    matrices, pairs = [], 0
    for a,b in phases:
        matrix = {}
        for i,j in combinations(a+b, 2):
            u,v = curves[i],curves[j]
            grid = sorted(set(u.positions) | set(v.positions))
            values = [u.at(y)-v.at(y) for y in grid]
            d = frames[i][0]-frames[j][0]
            if d:
                start, stop = values[0], values[-1]
                require(any(z != start+(stop-start)*(y-grid[0])/(grid[-1]-grid[0])
                            for y,z in zip(grid, values, strict=True)), "cross-specimen tie impossible under affine correction")
                pairs += 1
            lines = [(d*(y-anchor)/lever,z) for y,z in zip(grid, values, strict=True)]
            matrix[i,j] = envelope(lines)
            matrix[j,i] = envelope((-m,-z) for m,z in lines)
        matrices.append(matrix)
    return matrices, pairs


def path_envelope(order, matrix):
    edges = [matrix[i,j] for i,j in pairwise(order)]
    parts = []
    for i,edge in enumerate(edges):
        run = edge
        parts.extend(run.lines)
        for other in edges[i+1:]:
            run = sum_envelopes(run, other)
            parts.extend(run.lines)
    return envelope(parts)


def strict_clocks(orders, interval):
    available = []
    for order, lower, upper in orders:
        if (clock := clock_window(lower, upper, interval)) is not None:
            available.append((order, lower, upper, clock))
    return available


def readback(orders, matrices, h, radius):
    witnesses = {}
    for phase,order in orders.items():
        idx = PHASES.index(phase)
        matrix = matrices[idx]
        weights = [matrix[i,j].at(h) for i,j in pairwise(order)]
        path = max(sum(weights[i:j]) for i,j in combinations(range(len(order)), 2))
        step = (2*radius-path)/(len(order)+1)
        require(step > 0, "strict frame-order slack")
        offsets = {order[0]: -radius}
        for (i,j), d in zip(pairwise(order), weights, strict=True):
            offsets[j] = max(-radius, offsets[i]+d+step)
        require(all(abs(o) <= radius for o in offsets.values()), "bounded axial shifts")
        require(all(matrix[i,j].at(h)+offsets[i]-offsets[j] < 0 for i,j in combinations(order, 2)),
                "literal strict order across all frame pairs")
        witnesses[phase] = {"order": order, "offsets_mm": {str(i): o for i,o in offsets.items()}, "order_slack_mm": step}
    return witnesses


def evaluate(plan, old, source, prior_results, marker):
    frames, profiles = prior.read_frames(old, source)
    phases = phase_lists(old["phase_sizes"])
    matrices, nonaffine = geometry(plan, frames, profiles, phases)
    eligible = []
    for a,b in phases:
        rows = []
        for grouped in interleave(a,b):
            if all(len(group) == 1 for group in grouped):
                rows.append((tuple(group[0] for group in grouped), *constraints(grouped, frames)))
        eligible.append(rows)

    @lru_cache(maxsize=None)
    def curve(idx, order):
        return path_envelope(order, matrices[idx])

    @lru_cache(maxsize=None)
    def common(a,b):
        left, right = curve(0,a), curve(1,b)
        return envelope(left.lines+right.lines)

    records = {}
    for model, interval in old["clock_multiplier_intervals"].items():
        limits = tuple(map(Q, interval))
        phase = [strict_clocks(rows, limits) for rows in eligible]
        candidates = {key: [(curve(idx,o), (o,), clock) for o, _, _, clock in rows]
                      for idx,(key, rows) in enumerate(zip(PHASES, phase, strict=True))}
        candidates["shared"] = []
        for (a,l,u,_), (b,m,v,_) in product(*phase):
            if (clock := clock_window(l+m, u+v, limits)) is not None:
                candidates["shared"].append((common(a,b), (a,b), clock))
        for key, rows in candidates.items():
            names = PHASES if key == "shared" else (key,)
            for label in plan["relative_edge_tilt_halfwidths_mm"]:
                limit = None if label == "unbounded" else Q(label)
                options = []
                for f,order,clock in rows:
                    h,p = bound_minimum(f, limit)
                    rank = max(Q(0), p/2), p >= 0
                    options.append((rank, abs(h), h, order, clock))
                (e,opened), _, h, orders, (k,d) = min(options)
                radius = e+Q(plan["fixture_increment_mm"])*opened
                if limit == 0:
                    p = prior_results["cases"][f"strip/translation/{model}/{key}"]
                    require(e == Q(p["radius_infimum_mm"]) and opened != p["attained_at_infimum"], "unchanged zero-tilt limit")
                records[f"{model}/{key}/{label}"] = {"radius_infimum_mm": e, "attained_at_infimum": not opened,
                    "witness_radius_mm": radius, "edge_tilt_mm": h, "clock_rate": k, "clock_offset_cycles": d,
                    "eligible_clock_orders": len(rows), "witnesses": readback(dict(zip(names, orders, strict=True)), matrices, h, radius)}
    return marker | {"frames": frames, "source_rows_reopened": sum(len(v.positions) for v in profiles),
                     "cross_specimen_nonaffine_pairs": nonaffine, "cases": records}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, frozen = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh shared tilt study")
        claim(FREEZE, frozen)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == frozen and digest(FREEZE) == args.freeze_sha256, "pinned static tilt freeze")
    marker = {"study": frozen["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, evaluate(*inputs, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned static tilt study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical static tilt replay")
        print(args.study_sha256)
    else:
        from audit_autonomous_tilt import verify
        print(encoded(verify(*inputs, load(STUDY)) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
