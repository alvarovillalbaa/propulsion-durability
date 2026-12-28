"""Certify the continuous translation versus tilt-drift frontier."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-autonomous-front-tilt-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-autonomous-front-tilt-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_tilt_audit_correction as parent
from run_tilt_audit_correction import PHASES, claim, digest, encoded, load, phase_lists, primary, prior, require


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned corrected tilt receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"],
            "accepted corrected tilt study")
    files = {OWNER / p: h for p,h in proof["files_sha256"].items()} | {RECEIPT: pin}
    for path, want in files.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == want, "confined pinned sources")
    corrected, inputs, captured, method = parent.bind()
    require(load(parent.FREEZE) == method and digest(parent.FREEZE) == proof["freeze_sha256"]
            and digest(parent.STUDY) == proof["study_sha256"]
            and digest(primary.STUDY) == proof["scientific_capture_sha256"], "retained corrected audit and original scientific capture")
    cert = load(parent.STUDY)["independent_audit"]["clock_independent_pair_certificate"]
    require(cert["cycle_pairs"] == corrected["pair_cycle_ids"], "same phase-defining pairs")
    names = ("README.md", "protocol.json", "run_tilt_drift.py", "audit_tilt_drift.py")
    freeze = {"study": plan["study"], "source_sha256": {str(p.relative_to(OWNER)): h for p,h in files.items()},
              "files_sha256": {n: digest(HERE/n) for n in names}}
    return plan, inputs, captured, cert, freeze


def setup(inputs, captured, cert, decoder):
    tilt, old, source, _ = inputs
    frames, profiles = prior.read_frames(old, source, decoder)
    phases = phase_lists(old["phase_sizes"])
    shared = captured["cases"]["equal/shared/unbounded"]
    top = Q(shared["radius_infimum_mm"])
    require(top == Q(cert["lower_bound_mm"]) and not shared["attained_at_infimum"], "same open static-tilt endpoint")
    pairs = [tuple(next(i for i,f in enumerate(frames) if f[:2] == (s,n)) for s,n in enumerate(cycles))
             for cycles in cert["cycle_pairs"]]
    orders = {key: tuple(shared["witnesses"][key]["order"]) for key in PHASES}
    lines = [tuple(i for i in orders[key] if i in pair) for key,pair in zip(PHASES,pairs,strict=True)]
    clock = Q(shared["clock_rate"]), Q(shared["clock_offset_cycles"])
    return frames, profiles, phases, orders, lines, clock, top


def bounds(lower, higher):
    return (primary.envelope((2/m, -b/m) for m,b in lower.lines if m<0),
            primary.envelope((-2/m, b/m) for m,b in higher.lines if m>0))


def witness(orders, matrices, h, e):
    records = {}
    for i,key in enumerate(PHASES):
        records.update(primary.readback({key: orders[key]}, matrices, h[i], e))
    return {"translation_budget_mm": e, "phase_edge_tilts_mm": list(h), "actual_edge_tilt_drift_mm": abs(h[0]-h[1]),
            "witnesses": records}


def evaluate(plan, inputs, captured, cert, marker):
    frames, profiles, phases, orders, pairs, clock, top = setup(inputs, captured, cert, prior.read)
    model = inputs[0]
    matrices, nonaffine = primary.geometry(model, frames, profiles, phases)
    edges = [m[pair] for m,pair in zip(matrices,pairs,strict=True)]
    for m,pair in zip(matrices,pairs,strict=True):
        reversal = m[pair[::-1]]
        require(primary.bound_minimum(reversal,None)[1] >= 2*top, "opposite order excluded throughout the error range")
    lower, negative_upper = bounds(*edges)
    events = sorted({Q(0),top} | {t for t in lower.knots+negative_upper.knots if 0 < t < top})
    phase_costs = [primary.path_envelope(orders[key],m) for key,m in zip(PHASES,matrices,strict=True)]
    anchors = [primary.bound_minimum(curve,None)[0] for curve in phase_costs]
    require(all(p.at(h)<0 for p,h in zip(phase_costs,anchors,strict=True)), "strict zero-translation interior exists")

    def boundary(e):
        h1, h2 = lower.at(e), -negative_upper.at(e)
        require(h1 >= h2 and h1 < anchors[0] and anchors[1] < h2, "ordered feasible tilt boundaries")
        require(all(p.at(h) <= 2*e for p,h in zip(phase_costs,(h1,h2),strict=True)), "closure attains both boundaries")
        return {"translation_budget_mm": e, "lower_phase_edge_tilt_mm": h1,
                "higher_phase_edge_tilt_mm": h2, "drift_infimum_mm": h1-h2}

    grid = [boundary(e) for e in events]
    require(grid[-1]["drift_infimum_mm"] == 0 and all(a["drift_infimum_mm"] > b["drift_infimum_mm"] for a,b in pairwise(grid)),
            "continuous drift frontier ends at zero")
    cases = {}
    increment = Q(plan["witness_increment_mm"])
    for label in (*plan["translation_benchmarks_mm"], "static_boundary"):
        e = top if label == "static_boundary" else Q(label)
        require(0 <= e <= top, "benchmark inside the exact frontier")
        row = boundary(e)
        h = row["lower_phase_edge_tilt_mm"], row["higher_phase_edge_tilt_mm"]
        interior = sum(abs(a-b) for a,b in zip(anchors,h,strict=True))
        beta = min(Q(1), increment/interior)
        backed = [x+beta*(a-x) for x,a in zip(h,anchors,strict=True)]
        card = witness(orders,matrices,backed,e)
        require(row["drift_infimum_mm"] < card["actual_edge_tilt_drift_mm"] <= row["drift_infimum_mm"]+increment,
                "strict near-infimum drift witness")
        cases[label] = row | card
    h = grid[-1]["lower_phase_edge_tilt_mm"]
    return marker | {"frames": frames, "source_rows_reopened": sum(len(v.positions) for v in profiles),
                     "cross_specimen_nonaffine_pairs": nonaffine, "clock": list(clock),
                     "decisive_pairs_in_time_order": pairs, "strict_interior_tilts_mm": anchors,
                     "frontier_endpoints": grid, "benchmarks": cases,
                     "zero_drift_above_frontier": witness(orders,matrices,(h,h),top+increment)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, frozen = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh tilt drift study")
        claim(FREEZE, frozen)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == frozen and digest(FREEZE) == args.freeze_sha256, "pinned tilt drift freeze")
    marker = {"study": frozen["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, evaluate(*inputs, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned tilt drift study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical drift frontier replay")
        print(args.study_sha256)
    else:
        from audit_tilt_drift import verify
        sys.stdout.buffer.write(encoded(verify(*inputs, load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
