"""Test attainability limits of the quadratic registration bounds."""

import argparse
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-autonomous-front-bow-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-autonomous-front-bow-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_autonomous_bow as bow
from run_autonomous_bow import PHASES, claim, digest, encoded, load, require


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned quadratic bracket receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
            and receipt["byte_identical_replay"], "accepted bracket audit")
    paths = {OWNER / p:h for p,h in receipt["files_sha256"].items()} | {RECEIPT:pin}
    for path,want in paths.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == want,
                "confined pinned sources")
    old, inputs, captured, cert, frozen = bow.bind()
    require(old["edge_bow_bound_mm"] == plan["edge_bow_bound_mm"] and load(bow.FREEZE) == frozen
            and digest(bow.FREEZE) == receipt["freeze_sha256"] and digest(bow.STUDY) == receipt["study_sha256"],
            "retained original quadratic study")
    names = ("README.md", "protocol.json", "run_bow_exact.py", "audit_bow_exact.py")
    freeze = {"study": plan["study"], "source_sha256": {str(p.relative_to(OWNER)):h for p,h in paths.items()},
              "files_sha256": {name:digest(HERE/name) for name in names}}
    return plan, inputs, captured, cert, load(bow.STUDY), freeze


def boundary(label, card, pairs, orders, edges, signs):
    e = Q(label)
    necessary, = (c for c in card["pair_order_projections"] if c["status"] == "bounded")
    require(necessary["pairs"] == [list(p) for p in pairs], "same mandatory directions")
    q, h = Q(necessary["closest_bow_mm"]), Q(necessary["tilt_mm"])
    rows = [tuple(map(Q,r)) for r in necessary["upper_rows"]]
    require(len(rows) == 2 and rows[0][0] < 0 < rows[1][0] and q < 0
            and all(a*h+b*q+c == 0 for a,b,c in rows), "both necessary source rows bind")
    require(card["full_history_upper"]["status"] == "attained", "parent strict point at endpoint")
    chains = bow.chain_maxima(orders,edges,signs,h,q)
    return {"translation_mm": e, "tilt_mm": h, "edge_bow_mm": q,
            "affine_source_rows": [(a,b,c+2*e) for a,b,c in rows],
            "chain_demand_mm": {k:g for k,(g,_,_) in zip(PHASES,chains,strict=True)}}


def zero_screen(phases, decisive, rows, cap):
    fixed = set(decisive)
    base = set().union(*(rows(*p) for p in fixed))
    forced = set(fixed)
    assessments = []
    for phase,population in zip(PHASES,phases,strict=True):
        for i,j in product(*population):
            if (i,j) in fixed or (j,i) in fixed:
                continue
            directions = []
            for a,b in ((i,j),(j,i)):
                projection = bow.project(sorted(base | rows(a,b)),cap)
                if projection["status"] == "excluded":
                    forced.add((b,a))
                directions.append({"tested_order": (a,b), **projection})
            assessments.append({"phase": phase, "pair": (i,j), "directions": directions})
    joint = set().union(*(rows(*p) for p in forced))
    projection = bow.project(sorted(joint),cap)
    return {"assessments": assessments, "forced_orders": sorted(forced), "joint_projection": projection,
            "status": "excluded" if projection["status"] == "excluded" else "unresolved"}


def evaluate(plan, inputs, captured, cert, earlier, marker):
    frames, profiles, phases, schedule, decisive, clock, _ = bow.parent.setup(inputs,captured,cert,bow.prior.read)
    center,span = map(Q,(inputs[0]["tilt_anchor_mm"],inputs[0]["tilt_lever_arm_mm"]))
    curves = [bow.prior.crop(p,center-span,center+span) for p in profiles]
    signs = [s for s,_,_ in frames]
    orders = [schedule[phase] for phase in PHASES]

    @lru_cache(maxsize=None)
    def edges(i,j):
        return bow.polyline(curves[i],curves[j],center,span)

    @lru_cache(maxsize=None)
    def rows(i,j):
        return {bow.inequality(u,r,signs[i]-signs[j]) for u,r in edges(i,j)}

    endpoints = [boundary(label,earlier["cases"][label],decisive,orders,edges,signs)
                 for label in plan["translation_interval_endpoints_mm"]]
    closed = all(max(row["chain_demand_mm"].values()) <= 2*row["translation_mm"] for row in endpoints)
    affine = endpoints[0]["affine_source_rows"] == endpoints[1]["affine_source_rows"]
    return marker | {"frames": frames, "clock": list(clock), "decisive_orders": decisive,
                     "interval": {"status": "exact_open_infimum" if closed and affine else "brackets_retained",
                                  "endpoints": endpoints},
                     "zero_translation": zero_screen(phases,decisive,rows,Q(plan["edge_bow_bound_mm"]))}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, fixed = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh exact quadratic study")
        claim(FREEZE,fixed)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == fixed and digest(FREEZE) == args.freeze_sha256, "pinned exact quadratic freeze")
    marker = {"study":fixed["study"], "freeze_sha256":args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,evaluate(*inputs,marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned exact quadratic study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs,marker)), "byte-identical exact quadratic replay")
        print(args.study_sha256)
    else:
        from audit_bow_exact import verify
        sys.stdout.buffer.write(encoded(verify(*inputs,load(STUDY)) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
