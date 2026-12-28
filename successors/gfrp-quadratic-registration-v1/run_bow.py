"""Bound common axial scale with unrestricted quadratic registration."""

import argparse
from fractions import Fraction as Q
from heapq import heappop, heappush
from itertools import combinations, pairwise
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-relative-strip-v1")
sys.path.insert(0, str(PARENT))
import run_relative as relative
from run_relative import claim, digest, encode, exact_probe, need, radius_for, read

RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-relative-strip-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_bow.py", "audit_bow.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["previous_receipt_sha256"], "pinned relative-strip receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()), "verified prior sources")
    _, parent_plan, context, affine, old_method = relative.bind()
    old = PARENT / "results/study.json"
    need(read(PARENT / "freeze.json") == old_method and digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
         and digest(old) == receipt["study_sha256"], "pinned relative-strip capture")
    method = {"study": plan["study"], "previous_receipt_sha256": plan["previous_receipt_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, parent_plan, context, affine, read(old), method


def divided_weights(nodes):
    weights = [1/prod(x-y for y in nodes if y != x) for x in nodes]
    mass = sum(w for w in weights if w > 0)
    return [w/mass for w in weights]


def shift_cover(plan, frames, core, radius):
    start, stop = core
    divisions = plan["fixed_strip_segments"]
    nodes = [start + (stop-start)*i/divisions for i in range(divisions+1)]
    supports = [(ids, divided_weights([nodes[i] for i in ids]))
                for ids in combinations(range(len(nodes)), 4)]
    early, late = frames
    reference = [early.at(x) for x in nodes]

    def point(d):
        diff = [late.at(x+d)-y for x, y in zip(nodes, reference, strict=True)]
        best = (Q(-1), (), 0)
        for ids, weights in supports:
            response = sum(w*diff[i] for i, w in zip(ids, weights, strict=True))
            rank = abs(response), ids, 1 if response >= 0 else -1
            best = max(best, rank)
        width, ids, sign = best
        terms = [(nodes[i], sign*w) for i, w in zip(ids, divided_weights([nodes[i] for i in ids]), strict=True)]
        return width, terms

    nominal_width, anchor = point(Q(0))
    best = nominal_width, Q(0)
    initial_minimum = relative.lower_width(frames, (anchor, anchor), -2*radius, 2*radius)
    leaves = [(initial_minimum, -2*radius, 2*radius, anchor)]
    splits = 0
    threshold = Q(plan["fixed_strip_width_tolerance_mm"])
    while splits < plan["maximum_relative_shift_splits"] and best[0]-max(Q(0), leaves[0][0]) > threshold:
        _, low, high, _ = heappop(leaves)
        mid = (low+high)/2
        for a, b in ((low, mid), (mid, high)):
            shift = (a+b)/2
            val, terms = point(shift)
            best = min(best, (val, shift))
            heappush(leaves, (relative.lower_width(frames, (anchor, terms), a, b), a, b, terms))
        splits += 1
    low = max(Q(0), leaves[0][0])
    need(low <= best[0], "valid projected finite-grid bracket")
    return {"core_mm": core, "nodes_mm": nodes, "nominal_support": anchor, "nominal_grid_width_mm": nominal_width,
            "minimum_grid_width_mm": [low, best[0]], "best_relative_shift_mm": best[1], "splits": splits,
            "leaves": [{"shift_mm": [a, b], "support": terms, "contrast_minimum_mm": v}
                       for v, a, b, terms in sorted(leaves, key=lambda x: x[1])]}


class Corrected:
    def __init__(self, curve, origin, coefficient):
        self.curve = curve
        self.positions = curve.positions
        self.origin = origin
        self.coefficient = coefficient

    def at(self, x):
        return self.curve.at(x)-self.coefficient*(x-self.origin)**2


def attained_width(frames, strip, shifts, beta, slope):
    early_shift, late_shift = shifts
    early, late = frames
    center = sum(strip)/2
    knots = relative.common.grid(frames, shifts, strip)
    values = [late.at(x+late_shift)-early.at(x+early_shift)-beta*(x-center)**2-slope*x for x in knots]
    low, high = min(values), max(values)
    if beta:
        for i, (a, b) in enumerate(pairwise(knots)):
            at_a, at_b = values[i:i+2]
            local_slope = (at_b-at_a)/(b-a)+beta*(b-a)
            j = local_slope/(2*beta)
            if 0 < j < b-a:
                extremum = at_a+local_slope*j-beta*j*j
                low, high = min(low, extremum), max(high, extremum)
    return low, high


def witness(plan, frames, strip, shifts, allowed):
    center = sum(strip)/2
    early, late = frames

    def probe(beta):
        corrected = (early, Corrected(late, center+shifts[1], beta))
        fit = exact_probe(corrected, strip, shifts, allowed)
        slope = fit["slope"]
        low, high = attained_width(frames, strip, shifts, beta, slope)
        derivative = -sum(w*(x-center)**2 for x, w in fit["dual"])
        return (high-low, beta, slope, low, high), derivative

    best, _ = probe(Q(0))
    limit = Q(plan["witness_search_bow_coefficient_bound_per_mm"])
    a, b = -limit, limit
    for _ in range(plan["witness_search_steps"]):
        mid = (a+b)/2
        fit, derivative = probe(mid)
        best = min(best, fit)
        if derivative == 0:
            break
        if derivative > 0:
            b = mid
        else:
            a = mid
    width, beta, slope, low, high = best
    return {"shifts_mm": shifts, "quadratic_coefficient_per_mm": beta, "linear_coefficient": slope,
            "residual_range_mm": [low, high], "width_mm": width, "scale_deviation": radius_for(width, allowed)}


def evaluate(plan, parent_plan, context, affine, old, marker):
    inputs, _, _ = context
    cfg, data, _, rate_width = inputs
    cycles = parent_plan["decisive_pair_cycles"]
    strip, radius = data[2:4]
    core = strip[0]+radius, strip[1]-radius
    allowed = (cycles[1]-cycles[0])*rate_width+4*Q(cfg["reading_allowance_mm"])
    need(allowed == Q(old["allowed_width_mm"]), "same coupon and reading allowance")
    frames = relative.previous.source_frames(data, parent_plan["specimen"], cycles)
    projected = shift_cover(plan, frames, core, radius)
    shift = projected["best_relative_shift_mm"]
    prior_shifts = tuple(map(Q, affine["probes"][affine["pair_upper_probe"]]["shift_mm"]))
    trials = [witness(plan, frames, strip, xs, allowed) for xs in (prior_shifts, (Q(0), Q(0)), (-shift/2, shift/2))]
    lower = radius_for(projected["minimum_grid_width_mm"][0], allowed)
    upper = min(w["scale_deviation"] for w in trials)
    joint = Q(old["five_frame_minimum_radius"][1])
    need(0 <= lower <= upper <= joint and upper <= Q(old["pair_minimum_radius"][1]),
         "feasible pair and inherited five-frame enclosures")
    return marker | {"projection": projected, "allowed_width_mm": allowed, "pair_witnesses": trials,
                     "pair_scale_deviation": [lower, upper], "five_frame_scale_deviation": [lower, joint]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, parent_plan, context, affine, old, method = bind()
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh quadratic successor")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned quadratic method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, parent_plan, context, affine, old, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first quadratic capture")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(plan, parent_plan, context, affine, old, marker)),
             "byte-identical quadratic replay")
        print(args.study_sha256)
    else:
        from audit_bow import audit
        checked = audit(plan, parent_plan, context, affine, old, read(result), marker)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
