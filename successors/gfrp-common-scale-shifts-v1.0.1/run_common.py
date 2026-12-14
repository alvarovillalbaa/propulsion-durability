"""Certify a common axial scale over the continuous registration box."""

import argparse
from bisect import bisect_left
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-shifted-scale-v1")
sys.path.insert(0, str(PARENT))
import run_refinement as parent
from run_refinement import center, claim, digest, encode, model_rows, need, previous, read, shift_box, weighted_min
from scale import OBJECTIVE, grid

RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-shifted-scale-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_common.py", "audit_common.py")


def bind():
    plan = read(HERE / "protocol.json")
    failed = HERE.with_name("gfrp-common-scale-shifts-v1")
    path = failed / "results/failure.json"
    need(digest(path) == plan["first_failure_sha256"], "pinned first source-decode failure")
    failure = read(path)
    need(failure["status"] == "FAILED_BEFORE_FIRST_NUMERICAL_OUTCOME" and not (failed / "results/study.json").exists()
         and digest(failed / "freeze.json") == failure["freeze_sha256"]
         and digest(failed / "results/first-attempt.json") == failure["first_attempt_sha256"]
         and all(plan[k] == v for k,v in read(failed / "protocol.json").items() if k != "study"),
         "same scientific protocol after correcting fractional coordinates")
    need(digest(RECEIPT) == plan["shifted_scale_receipt_sha256"], "pinned shifted-scale receipt")
    receipt = read(RECEIPT)
    pins = receipt["files_sha256"]
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in pins.items()),
         "same exact continuous-shift evidence")
    context, upstream = parent.bind()
    prefix = f"successors/{PARENT.name}/"
    previous_study = parent.saved(parent.admit(upstream, pins[prefix + "freeze.json"]), pins[prefix + "results/study.json"])
    _, inputs, prior, name, cycles, _ = context
    need(name == plan["specimen"] == prior["joint"]["specimen"] and cycles == plan["decisive_pair_cycles"]
         and prior["joint"]["cycles"] == plan["whole_sequence_cycles"], "same pair and five-frame roster")
    freeze = {"study": plan["study"], "shifted_scale_receipt_sha256": plan["shifted_scale_receipt_sha256"],
              "first_failure_sha256": plan["first_failure_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, (inputs, prior, previous_study), freeze


def radius_for(width, allowed):
    return max(Q(0), 1 - allowed / width) if width > 0 else Q(0)


def hull(points, orientation):
    chain = []
    for x, y in points:
        while len(chain) >= 2:
            a, b = chain[-2:]
            turn = (b[0] - a[0]) * (y - b[1]) - (b[1] - a[1]) * (x - b[0])
            if orientation * turn > 0:
                break
            chain.pop()
        chain.append((x, y))
    return chain


def envelope(chain, xs, x):
    i = bisect_left(xs, x)
    if xs[i] == x:
        return chain[i][1], [(x, Q(1))], i
    left, right = chain[i-1], chain[i]
    frac = (x - left[0]) / (right[0] - left[0])
    return (1-frac)*left[1] + frac*right[1], [(left[0], 1-frac), (right[0], frac)], i


def support_slope(chain, i):
    a, b = chain[i-1:i+1]
    return (b[1] - a[1]) / (b[0] - a[0])


def exact_probe(frames, strip, shifts, allowed):
    a, b = shifts
    earlier, later = frames
    points = [(x, later.at(x+b)-earlier.at(x+a)) for x in grid(frames, shifts, strip)]
    lower, upper = [hull(points, sign) for sign in (1, -1)]
    lx, ux = [tuple(x for x, _ in chain) for chain in (lower, upper)]
    width = Q(0)
    slope = support_slope(lower, 1)
    witness = []
    for x in sorted(set(lx) | set(ux)):
        lo, low_weights, li = envelope(lower, lx, x)
        hi, high_weights, ui = envelope(upper, ux, x)
        if hi - lo <= width:
            continue
        width = hi - lo
        witness = [[y, w] for y, w in high_weights] + [[y, -w] for y, w in low_weights]
        # A positive vertical gap makes x interior and places it on one hull edge.
        slope = support_slope(lower, li) if len(low_weights) == 2 else support_slope(upper, ui)
    mins = [z - slope*x for x, z in points]
    need(max(mins)-min(mins) == width, "supporting slope attains the three-point width")
    return {"shift_mm": shifts, "width_mm": width, "slope": slope, "min_intercept_mm": min(mins),
            "dual": witness, "minimum_radius": radius_for(width, allowed)}


def key_for(shifts):
    return ",".join(map(str, shifts))


def geometries(box, centre, weights, strip):
    yield "fixed", box
    if not weights:
        return
    for axis, name in enumerate(("early_locked", "late_locked")):
        lo, hi = box[axis]
        shift = centre[axis]
        if min(weights) + shift - hi < strip[0] or max(weights) + shift - lo > strip[1]:
            continue
        spans = list(box)
        spans[axis] = shift, shift
        other_lo, other_hi = box[1-axis]
        spans[1-axis] = other_lo + shift - hi, other_hi + shift - lo
        yield name, spans


def lower_support(frames, strip, box, proof, allowed):
    weights = {Q(y): Q(w) for y, w in proof["dual"]}
    early = {y: -w for y, w in weights.items()}
    candidates = []
    for method, spans in geometries(box, proof["shift_mm"], weights, strip):
        coeff = [weighted_min(f, strip, span, w) for f, span, w in zip(frames, spans, (early, weights), strict=True)]
        candidates.append((radius_for(sum(coeff), allowed), method, coeff))
    return max(candidates)


def joint_probes(plan, inputs, prior, shifts, archived):
    registration, inherited, _, width = inputs
    strip = inherited[2]
    cycles = plan["whole_sequence_cycles"]
    name = plan["specimen"]
    frames = previous.source_frames(inherited, name, cycles)
    kernel, simplex, linear = previous.kernel()
    seen = {}
    failures = {}
    best = (Q(prior["joint"]["nominal"]["common"]["minimum_radius"]), prior["joint"]["nominal"]["common"]["probe"])
    for offsets in dict.fromkeys(((*shifts, Q(0), Q(0), Q(0)), (*shifts, shifts[1], shifts[1], shifts[1]))):
        key = previous.probe_id(name, cycles, offsets, True)
        if archived is not None and key in archived["refusals"]:
            failures[key] = archived["refusals"][key]
            continue
        names, constraints = model_rows(frames, cycles, offsets, strip, width, Q(registration["reading_allowance_mm"]), common=True)
        if archived is None:
            try:
                point, dual, history = previous.reduced_basis(registration, kernel, simplex, linear, names, constraints, strip)
            except ValueError as error:
                failures[key] = str(error)
                continue
            basis = history[-1]["attempts"][-1]["basis"]
        else:
            basis = archived["probes"][key]["basis"]
            point, dual = linear.reconstruct(kernel, names, constraints, OBJECTIVE, basis)
        seen[key] = {"point": point, "basis": basis, "dual": [[x["row_id"], x["weight"]] for x in dual]}
        best = min(best, (point["r"], key))
    return {"upper_radius": best[0], "upper_probe": best[1], "probes": seen, "refusals": failures}


def evaluate(plan, context, marker, archived=None):
    inputs, prior, inherited = context
    registration, data, _, width = inputs
    name, cycles = plan["specimen"], plan["decisive_pair_cycles"]
    frames = previous.source_frames(data, name, cycles)
    strip, radius = data[2:4]
    allowed = (cycles[1] - cycles[0])*width + 4*Q(registration["reading_allowance_mm"])
    probes, leaves = {}, {}

    def point(shifts):
        key = key_for(shifts)
        if key not in probes:
            probes[key] = exact_probe(frames, strip, shifts, allowed)
        return key

    zero = point((Q(0), Q(0)))
    old_point = inherited["new_probes"][inherited["upper_probe"]]
    old_shifts = tuple(map(Q, old_point["shifts_mm"]))
    point(old_shifts)
    same = next(r["nominal_common_radius"] for r in prior["intervals"] if r["specimen"] == name and r["cycles"] == cycles)
    need(Q(same) == probes[zero]["minimum_radius"], "hull proof reproduces nominal common-scale LP")
    global_floor = Q(inherited["lower_radius"])

    def visit(path, prior_key):
        box = shift_box(radius, path)
        key = point(center(box))
        best = max((*lower_support(frames, strip, box, probes[k], allowed), k)
                   for k in dict.fromkeys((key, prior_key)) if k is not None)
        lower, method, coeff, support = best
        leaves[path] = {"lower_radius": lower, "method": method, "column_minima_mm": coeff, "probe": support}

    def best_point():
        return min((p["minimum_radius"], key) for key, p in probes.items())

    for path in sorted(inherited["leaves"]):
        visit(path, None)
    splits = 0
    while splits < plan["maximum_additional_rectangles_splits"]:
        path = min(leaves, key=lambda x: (leaves[x]["lower_radius"], x))
        if best_point()[0] - max(global_floor, leaves[path]["lower_radius"]) <= Q(plan["target_radius_bracket_width"]):
            break
        held = leaves.pop(path)["probe"]
        for side in "01":
            visit(path + side, held)
        splits += 1
        if archived is None and splits % 80 == 0:
            print("splits", splits, flush=True)
    lower = max(global_floor, min(x["lower_radius"] for x in leaves.values()))
    upper, best = best_point()
    joint = joint_probes(plan, inputs, prior, probes[best]["shift_mm"], None if archived is None else archived["joint"])
    need(lower <= upper <= joint["upper_radius"], "attained pair and five-frame enclosures")
    return marker | {"allowed_width_mm": allowed, "pair_lower_radius": lower, "pair_upper_radius": upper, "pair_upper_probe": best,
                     "splits": splits, "leaves": leaves, "probes": probes,
                     "target_met": upper-lower <= Q(plan["target_radius_bracket_width"]),
                     "joint": {"lower_radius": lower, **joint}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, context, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh common scale trial")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and read(FREEZE) == method, "pinned common-scale method")
    marker = {"study": method["study"], "freeze_sha256": pin}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, context, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first common-scale capture")
    saved = read(result)
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(plan, context, marker, saved)), "byte-identical hull and shift replay")
        print(args.study_sha256)
    else:
        from audit_common import audit
        out = audit(plan, context, saved, marker)
        sys.stdout.buffer.write(encode(out | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
