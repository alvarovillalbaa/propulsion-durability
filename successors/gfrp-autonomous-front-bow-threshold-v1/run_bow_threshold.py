"""Lift zero-translation exclusions into a positive translation threshold."""

import argparse
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-autonomous-front-bow-exact-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-autonomous-front-bow-exact-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_bow_exact as exact
from run_bow_exact import PHASES, bow, claim, digest, encoded, load, require


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned exact frontier receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS"
            and proof["byte_identical_replay"], "accepted exact frontier")
    sources = {OWNER / p:h for p,h in proof["files_sha256"].items()} | {RECEIPT:pin}
    for path,want in sources.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == want,
                "confined pinned sources")
    old, inputs, captured, cert, brackets, frozen = exact.bind()
    require(old["edge_bow_bound_mm"] == plan["edge_bow_bound_mm"]
            and old["translation_interval_endpoints_mm"][0] == plan["upper_translation_mm"]
            and load(exact.FREEZE) == frozen and digest(exact.FREEZE) == proof["freeze_sha256"]
            and digest(exact.STUDY) == proof["study_sha256"], "same frozen registration model")
    names = ("README.md", "protocol.json", "run_bow_threshold.py", "audit_bow_threshold.py")
    freeze = {"study": plan["study"], "source_sha256": {str(p.relative_to(OWNER)):h for p,h in sources.items()},
              "files_sha256": {name:digest(HERE/name) for name in names}}
    return plan, inputs, captured, cert, brackets, load(exact.STUDY), freeze


def lift(rows, cap):
    a = b = c = source_weight = Q(0)
    caps = {(0,1,-cap),(0,-1,-cap)}
    for row in rows:
        x,y,z = row
        weight = 1/abs(x) if x else Q(1)
        a += weight*x
        b += weight*y
        c += weight*z
        if row not in caps:
            source_weight += weight
    require(a == 0 and b != 0, "oriented bound with tilt eliminated")
    return b, 2*source_weight/b, -c/b


def intersect(card, cap):
    require(card["status"] == "excluded", "retained crossed bounds")
    lower, upper = [[tuple(map(Q,r)) for r in card[key]] for key in ("lower_rows","upper_rows")]
    a,m,b = lift(lower,cap)
    c,n,d = lift(upper,cap)
    e = (b-d)/(n-m)
    require(a < 0 < c and m <= 0 <= n and n > m and e > 0, "opposing bounds imply a strict positive threshold")
    q = n*e+d
    return {"order": card["tested_order"], "lower_affine_mm": [m,b], "upper_affine_mm": [n,d],
            "translation_threshold_mm": e, "crossing_bow_mm": q}


def evaluate(plan, inputs, captured, cert, brackets, former, marker):
    frames, profiles, phases, schedule, decisive, clock, _ = bow.parent.setup(inputs,captured,cert,bow.prior.read)
    cap, ceiling = map(Q,(plan["edge_bow_bound_mm"],plan["upper_translation_mm"]))
    require(former["interval"]["status"] == "exact_open_infimum" and former["zero_translation"]["status"] == "excluded",
            "accepted predecessor outcomes")
    obstructing, = (c for c in former["zero_translation"]["assessments"] if c["pair"] == plan["higher_load_pair"])
    branches = [intersect(card,cap) for card in obstructing["directions"]]
    best = min(range(len(branches)),key=lambda i:branches[i]["translation_threshold_mm"])
    e, q = (branches[best][key] for key in ("translation_threshold_mm","crossing_bow_mm"))
    require(0 < e < ceiling and abs(q) <= cap, "boundary inside the registered domain")
    active = [tuple(map(Q,row)) for row in obstructing["directions"][best]["upper_rows"]]
    a,b,c = next(row for row in active if row[0] != 0)
    h = (2*e-b*q-c)/a
    require(all(a*h+b*q+c == 2*e for a,b,c in active), "common binding tilt")

    center,span = map(Q,(inputs[0]["tilt_anchor_mm"],inputs[0]["tilt_lever_arm_mm"]))
    curves = [bow.prior.crop(p,center-span,center+span) for p in profiles]
    signs = [s for s,_,_ in frames]
    orders = [schedule[phase] for phase in PHASES]

    @lru_cache(maxsize=None)
    def edges(i,j):
        return bow.polyline(curves[i],curves[j],center,span)

    maxima = bow.chain_maxima(orders,edges,signs,h,q)
    required = max(d/2 for d,_,_ in maxima)
    closure = required <= e
    upper_edge = min(ceiling,max(required,e))
    anchor = brackets["cases"][plan["upper_translation_mm"]]["full_history_upper"]
    require(anchor["status"] == "attained", "registered strict witness")
    old_h, old_q = Q(anchor["tilt_mm"]), Q(anchor["edge_bow_mm"])
    if upper_edge < ceiling:
        w_h, w_q = (h+old_h)/2, (q+old_q)/2
    else:
        w_h, w_q = old_h,old_q
    w_e = (upper_edge+ceiling)/2
    strict = bow.witness(orders,bow.chain_maxima(orders,edges,signs,w_h,w_q),w_e)
    earlier = former["interval"]["endpoints"][0]
    same_frontier = closure and q < 0 and active == [tuple(map(Q,r)) for r in earlier["affine_source_rows"]]
    return marker | {"frames": frames, "clock": list(clock), "decisive_orders": decisive, "pair_order_bounds": branches,
                     "translation_lower_mm": e, "translation_upper_infimum_bound_mm": upper_edge,
                     "threshold_status": "exact_open" if closure else "bracketed",
                     "affine_extension_status": "exact_between_threshold_and_ceiling" if same_frontier else "unresolved",
                     "boundary": {"tilt_mm": h, "edge_bow_mm": q,
                                  "phase_chain_demands_mm": {p:d for p,(d,_,_) in zip(PHASES,maxima,strict=True)}},
                     "strict_witness": {"tilt_mm":w_h,"edge_bow_mm":w_q,"translation_mm":w_e,"phases":strict}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, frozen = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh translation threshold study")
        claim(FREEZE,frozen)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == frozen and digest(FREEZE) == args.freeze_sha256, "pinned translation threshold freeze")
    marker = {"study":frozen["study"], "freeze_sha256":args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,evaluate(*inputs,marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned translation threshold study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs,marker)), "byte-identical translation threshold replay")
        print(args.study_sha256)
    else:
        from audit_bow_threshold import verify
        sys.stdout.buffer.write(encoded(verify(*inputs,load(STUDY)) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
