"""Certify a common scale using a fixed strip and one relative shift."""

import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from heapq import heappop, heappush
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-common-scale-shifts-v1.0.1")
sys.path.insert(0, str(PARENT))
import run_common as common
from run_common import claim, digest, encode, exact_probe, need, previous, radius_for, read

RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-common-scale-shifts-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_relative.py", "audit_relative.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["common_scale_receipt_sha256"], "pinned common-scale receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()), "verified inherited evidence")
    old_plan, context, old_method = common.bind()
    source = PARENT / "results/study.json"
    need(digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
         and read(PARENT / "freeze.json") == old_method and digest(source) == receipt["study_sha256"],
         "pinned full-strip study")
    method = {"study": plan["study"], "common_scale_receipt_sha256": plan["common_scale_receipt_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, old_plan, context, read(source), method


def lower_width(frames, terms, a, b):
    """Minimize the maximum of two fixed contrast responses on [a,b]."""
    earlier, later = frames
    knots = {a, b}
    fixed = [sum(w*earlier.at(y) for y, w in triplet) for triplet in terms]
    for triplet in terms:
        for y, _ in triplet:
            left = bisect_right(later.positions, y+a)
            right = bisect_left(later.positions, y+b)
            knots.update(x-y for x in later.positions[left:right])
    lines = [tuple(sum(w*later.at(y+d) for y, w in triplet)-baseline
                   for triplet, baseline in zip(terms, fixed, strict=True))
             for d in sorted(knots)]
    best = min(map(max, lines))
    for (a0, a1), (b0, b1) in pairwise(lines):
        diff_a, diff_b = a0-a1, b0-b1
        if diff_a*diff_b < 0:
            pos = diff_a/(diff_a-diff_b)
            best = min(best, a0 + pos*(b0-a0))
    return best


def evaluate(plan, old_plan, context, archived, marker):
    inputs, _, _ = context
    registration, data, _, rate_width = inputs
    left, right = data[2]
    h = data[3]
    central = left+h, right-h
    cycles = old_plan["decisive_pair_cycles"]
    allowed = (cycles[1]-cycles[0])*rate_width+4*Q(registration["reading_allowance_mm"])
    need(central[0] < central[1] and allowed == Q(archived["allowed_width_mm"]) > 0, "same admissible strip width")
    frames = previous.source_frames(data, old_plan["specimen"], cycles)
    point = archived["probes"][archived["pair_upper_probe"]]
    early_shift = Q(point["shift_mm"][0])
    anchor = [(Q(y)+early_shift, Q(w)) for y, w in point["dual"]]
    need(len(anchor) == 3 and all(central[0] <= y <= central[1] for y, _ in anchor), "archived triplet inside fixed strip")
    pair_upper, joint_upper = Q(archived["pair_upper_radius"]), Q(archived["joint"]["upper_radius"])
    global_floor = Q(archived["pair_lower_radius"])
    leaves = []
    probes = {}

    def cover(a, b):
        mid = (a+b)/2
        probe = exact_probe(frames, central, (Q(0), mid), allowed)
        probes[str(mid)] = probe
        lower = lower_width(frames, (anchor, probe["dual"]), a, b)
        heappush(leaves, (lower, a, b))
        return probe["width_mm"]

    projected_upper = cover(-2*h, 2*h)
    splits = 0
    while splits < plan["maximum_relative_shift_splits"]:
        width, a, b = leaves[0]
        lower = max(radius_for(width, allowed), global_floor)
        if lower == joint_upper or width == projected_upper:
            break
        heappop(leaves)
        midpoint = (a+b)/2
        projected_upper = min(projected_upper, cover(a, midpoint), cover(midpoint, b))
        splits += 1
    width = leaves[0][0]
    lower = max(radius_for(width, allowed), global_floor)
    need(width <= projected_upper and 0 <= lower <= pair_upper <= joint_upper, "attained full-strip brackets")
    target = Q(plan["target_radius_bracket_width"])
    return marker | {"fixed_strip_mm": central, "allowed_width_mm": allowed, "relative_shift_mm": [-2*h, 2*h],
                     "anchored_triplet": anchor, "projected_minimum_width_mm": [width, projected_upper],
                     "pair_minimum_radius": [lower, pair_upper], "five_frame_minimum_radius": [lower, joint_upper],
                     "pair_target_met": pair_upper-lower <= target, "five_frame_target_met": joint_upper-lower <= target,
                     "splits": splits, "probes": probes,
                     "cover": [[a, b, low] for low, a, b in sorted(leaves, key=lambda x: x[1])]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, old_plan, context, archived, method = bind()
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh relative-strip successor")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and read(FREEZE) == method, "pinned relative-strip method")
    marker = {"study": method["study"], "freeze_sha256": pin}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, old_plan, context, archived, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first relative-strip capture")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(plan, old_plan, context, archived, marker)), "byte-identical relative-strip replay")
        print(args.study_sha256)
    else:
        from audit_relative import audit
        checked = audit(plan, old_plan, context, archived, read(result), marker)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
