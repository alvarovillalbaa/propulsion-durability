"""Certify a joint nominal-scale DEM_02 registration with smooth corrections."""

import argparse
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PAIR = HERE.with_name("gfrp-smooth-registration-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-smooth-registration-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_joint.py", "audit_joint.py", "tests/test_joint.py")

sys.path.insert(0, str(PAIR))
sys.path.insert(0, str(OWNER / "tools"))
import run_smooth as parent
from run_smooth import claim, digest, encode, growth, need, read
from check_triple_box_registration import ThirdPrimitive, primary, third_difference


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["pair_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned smooth pair receipt")
    receipt = read(RECEIPT)
    triple = receipt["post_capture_witness_refinement"]
    need(receipt["status"] == receipt["independent_audit"]["status"] == triple["status"] == "PASS"
         and receipt["byte_identical_replay"]
         and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items())
         and digest(OWNER / triple["script"]) == triple["script_sha256"], "same pair method and refinement")
    study = PAIR / "results/study.json"
    need(digest(study) == receipt["study_sha256"] == triple["study_sha256"]
         and digest(PAIR / "freeze.json") == receipt["freeze_sha256"], "same frozen pair outcome")
    lower_plan, source_plan, context, _, method = parent.bind()
    need(read(PAIR / "freeze.json") == method, "same frozen pair method")
    freeze = {"study": plan["study"], "pair_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, lower_plan, source_plan, context, read(study), triple, freeze


def source_inputs(source_plan, context, triple):
    registration, data, _, width = context[0]
    strip, radius = data[2:4]
    core = strip[0]+radius, strip[1]-radius
    error = Q(registration["reading_allowance_mm"])
    cycles = source_plan["whole_sequence_cycles"]
    frames = parent.parent.relative.previous.source_frames(data, source_plan["specimen"], cycles)
    best = triple["candidates"][triple["best_case"][0]]
    first, second = map(Q, best["shifts_mm"])
    shifts = {"all_zero": [Q(0)]*len(cycles), "pair_witness_then_second_shift": [first]+[second]*(len(cycles)-1)}
    return frames, cycles, strip, core, radius, width, error, shifts


def pair_key(i, j):
    return f"{i}/{j}"


def graph(cycles, width, error, ranges):
    edges = []
    for i, j in combinations(range(len(cycles)), 2):
        lo, hi = ranges[pair_key(i, j)]
        edges.extend(((i, j, (cycles[j]-cycles[i])*width+2*error-hi), (j, i, 2*error+lo)))
    return edges


def solve_offsets(n, edges):
    points = [Q(0)]*n
    previous = [None]*n
    for _ in range(n):
        moved = None
        for k, (a, b, weight) in enumerate(edges):
            candidate = points[a]+weight
            if candidate < points[b]:
                points[b], previous[b], moved = candidate, k, b
        if moved is None:
            return {"offsets_mm": [v-points[0] for v in points]}
    for _ in range(n):
        moved = edges[previous[moved]][0]
    cycle = []
    start = moved
    while True:
        idx = previous[moved]
        cycle.append(idx)
        moved = edges[idx][0]
        if moved == start:
            break
    cycle.reverse()
    need(sum(edges[i][2] for i in cycle) < 0, "negative offset cycle")
    return {"negative_cycle_edge_indices": cycle}


def residual_at(base, x, r):
    true = base.value_and_primitives(x)[0]
    averaged = third_difference([base.value_and_primitives(x+k*r)[2] for k in (-3, -1, 1, 3)])/(2*r)**3
    return true-averaged


def screen_points(plan, strip):
    a, b = strip
    step = Q(plan["screen_step_mm"])
    need(step > 0 and (b-a) % step == 0, "uniform screening grid")
    return [a+i*step for i in range(int((b-a)/step)+1)]


def attempt(plan, bases, cycles, strip, width, error, r):
    qgrid = screen_points(plan, strip)
    coarse = {}
    for key, base in bases.items():
        values = [residual_at(base, q, r) for q in qgrid]
        coarse[key] = min(values), max(values)
    screen = solve_offsets(len(cycles), graph(cycles, width, error, coarse))
    if "offsets_mm" not in screen:
        return {"half_width_mm": r, "status": "excluded_on_registered_grid",
                "sample_ranges_mm": coarse, **screen}

    dense = {}
    for key, base in bases.items():
        i, j = map(int, key.split("/"))
        allowed = (cycles[j]-cycles[i])*width+4*error
        third, lo, hi, sample, depth, pieces = primary(base, r, allowed)
        dense[key] = {"range_mm": [lo, hi], "half_third_derivative_span_per_mm2": third,
                      "sample_width_mm": sample, "subdivision_depth": depth, "pieces": pieces}
    spans = {key: fit["range_mm"] for key, fit in dense.items()}
    solved = solve_offsets(len(cycles), graph(cycles, width, error, spans))
    status = "attained" if "offsets_mm" in solved else "unresolved_dense_enclosure"
    return {"half_width_mm": r, "status": status, "sample_ranges_mm": coarse, "full_pairs": dense,
            "per_image_cap_per_mm2": max(f["half_third_derivative_span_per_mm2"] for f in dense.values()), **solved}


def evaluate(plan, lower_plan, frame, pair_study, marker):
    frames, cycles, strip, core, radius, width, error, shifts = frame
    pairs = list(combinations(range(len(cycles)), 2))
    lower = {}
    for i, j in pairs:
        key = pair_key(i, j)
        # The decisive pair uses the identical passed predecessor cover.
        projected = (pair_study["projected"] if (i, j) == (0, 1) else
                     parent.projection(lower_plan, (frames[i], frames[j]), core, radius,
                                       (cycles[j]-cycles[i])*width+4*error))
        lower[key] = projected
        print(f"Checked curvature floor for {cycles[i]}–{cycles[j]}", file=sys.stderr, flush=True)
    floor = max(Q(v["minimum_grid_per_mm2"][0]) for v in lower.values())
    tried = []
    feasible = []
    for name in plan["shift_candidates"]:
        offsets = shifts[name]
        need(all(abs(s) <= radius for s in offsets), "admissible translations")
        bases = {pair_key(i, j): ThirdPrimitive(growth((frames[i], frames[j]), strip, (offsets[i], offsets[j])))
                 for i, j in pairs}
        records = []
        for r in map(Q, plan["tripled_box_half_widths_mm"]):
            result = attempt(plan, bases, cycles, strip, width, error, r)
            records.append(result)
            print(f"{name}, half-width {r}: {result['status']}", file=sys.stderr, flush=True)
            if result["status"] == "attained":
                feasible.append((result["per_image_cap_per_mm2"], name))
                break
        tried.append({"name": name, "shifts_mm": offsets, "trials": records})
    best = min(feasible) if feasible else None
    need(best is None or floor <= best[0], "joint lower and feasible upper bounds")
    return {**marker, "cycles": cycles, "strip_mm": strip, "coupon_width_mm_per_cycle": width,
            "reading_allowance_mm": error, "pair_projections": lower, "shift_candidates": tried,
            "joint_minimum_per_mm2": [floor, None if best is None else best[0]],
            "best_candidate": None if best is None else best[1]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, lower_plan, source_plan, context, pair, triple, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh joint smooth study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == freeze, "pinned joint smooth method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(read(first) == marker and digest(result) == args.study_sha256, "pinned joint smooth capture")
    frame = source_inputs(source_plan, context, triple)
    if args.action == "audit":
        from audit_joint import audit
        print(encode(audit(plan, lower_plan, frame, pair, marker, result)).decode(), end="")
        return
    value = evaluate(plan, lower_plan, frame, pair, marker)
    if args.action == "capture":
        claim(result, value)
    else:
        need(result.read_bytes() == encode(value), "byte-identical joint smooth registration")
    print(digest(result))


if __name__ == "__main__":
    main()
