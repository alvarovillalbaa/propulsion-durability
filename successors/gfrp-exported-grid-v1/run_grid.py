"""Transport the static quadratic compatibility proof to frame-specific pitches."""

import argparse
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate,combinations,pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-autonomous-front-bow-threshold-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-autonomous-front-bow-threshold-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0,str(PARENT))
import run_bow_threshold as parent
from run_bow_threshold import PHASES,bow,claim,digest,encoded,load,require


def bind():
    plan = load(HERE/"protocol.json")
    receipt = load(RECEIPT)
    pin = plan["parent_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"] and receipt["gitless"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS","accepted uniform threshold")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path,want in paths.items():
        src = OWNER/path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,"confined pinned sources")
    old,inputs,captured,cert,brackets,exact,method = parent.bind()
    require(load(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"]
            and digest(parent.STUDY) == receipt["study_sha256"]
            and old["edge_bow_bound_mm"] == plan["edge_bow_bound_mm"]
            and old["higher_load_pair"] == plan["higher_load_pair"]
            and old["upper_translation_mm"] == plan["uniform_reference_mm"],"same frozen family")
    method = {"study": plan["study"],"source_sha256": paths,
              "files_sha256": {name:digest(HERE/name) for name in ("README.md","protocol.json","run_grid.py","audit_grid.py")}}
    return plan,inputs,captured,cert,brackets,exact,method


def lattice(profile):
    p = (profile.positions[-1]-profile.positions[0])/(len(profile.positions)-1)
    transverse = max(abs((y-profile.positions[0])/p-i) for i,y in enumerate(profile.positions))
    axial = [(x-profile.extension[0])/p for x in profile.extension]
    return {"pitch_mm": p,"source_rows": len(profile.positions),
            "transverse_max_fractional_residual": transverse,
            "axial_max_fractional_residual": max(abs(x-round(x)) for x in axial)}


def projected(card, allowed_pairs, rows, pitch, cap):
    require(card["status"] == "excluded","earlier crossed affine bounds")
    caps = {(0,1,-cap),(0,-1,-cap)}
    bank = {pair: rows(*pair) for pair in allowed_pairs}
    terms = {}
    for side in ("lower","upper"):
        vector = [Q(0)]*4
        selected = []
        for raw in card[side+"_rows"]:
            a,b,c = row = tuple(map(Q,raw))
            pairs = [k for k,exists in bank.items() if row in exists]
            require(len(pairs) == int(row not in caps),"unique source or bow-domain attribution")
            pair = pairs[0] if pairs else None
            budget = sum(pitch[k] for k in pair) if pair else Q(0)
            weight = 1/abs(a) if a else Q(1)
            vector = [v+weight*x for v,x in zip(vector,(a,b,c,budget),strict=True)]
            selected.append({"pair": pair,"row": row,"pitch_sum_mm": budget})
        a,b,c,w = vector
        require(a == 0 and b*(1 if side == "upper" else -1) > 0,"oriented affine bow bound")
        terms[side] = {"chosen_terms": selected,"intercept": -c/b,"slope": w/b}
    low,high = terms["lower"],terms["upper"]
    limit = (low["intercept"]-high["intercept"])/(high["slope"]-low["slope"])
    require(low["slope"] <= 0 <= high["slope"] and limit > 0,"positive crossed-bound root")
    return {"tested_order": card["tested_order"],"bounds": terms,"fraction_threshold": limit}


def chain_demands(orders,edges,signs,h,q,pitch,r):
    cases = {}
    for phase in PHASES:
        order = orders[phase]
        maxima = [bow.maximum(edges(i,j),signs[i]-signs[j],h,q)[0] for i,j in pairwise(order)]
        prefix = list(accumulate(maxima,initial=Q(0)))
        required,i,j = max(((prefix[j]-prefix[i])/(pitch[order[i]]+pitch[order[j]]),i,j)
                           for i,j in combinations(range(len(order)),2))
        keep = {"exact_required_fraction": required,"binding_interval": [order[i],order[j]],
                "adjacent_demands_mm": maxima}
        if r > required:
            step = min(((pitch[order[a]]+pitch[order[b]])*r-(prefix[b]-prefix[a]))/(b-a+1)
                       for a,b in combinations(range(len(order)),2))/2
            values = {order[0]:-r*pitch[order[0]]}
            for (a,b),m in zip(pairwise(order),maxima,strict=True):
                values[b] = max(-r*pitch[b],values[a]+m+step)
            require(all(abs(v) <= r*pitch[k] for k,v in values.items()),"bounded heterogeneous witness")
            keep["witness_pitch_fraction"] = r
            keep["constant_reading_errors_mm"] = {str(k):v for k,v in values.items()}
        cases[phase] = keep
    return cases


def calculate(plan,inputs,captured,cert,brackets,exact,marker):
    frames,profiles,_,orders,decisive,clock,_ = bow.parent.setup(inputs,captured,cert,bow.prior.read)
    records = [lattice(p) for p in profiles]
    require(all(v["axial_max_fractional_residual"] <= Q(plan["axial_lattice_max_residual_in_pitch"])
                and v["transverse_max_fractional_residual"] <= Q(plan["transverse_lattice_max_residual_in_pitch"])
                for v in records),"registered lattice sensitivity")
    pitch = [v["pitch_mm"] for v in records]
    uniform,cap = map(Q,(plan["uniform_reference_mm"],plan["edge_bow_bound_mm"]))
    guard = uniform/max(pitch)
    h0,h1 = map(Q,(inputs[0]["tilt_anchor_mm"],inputs[0]["tilt_lever_arm_mm"]))
    curves = [bow.prior.crop(v,h0-h1,h0+h1) for v in profiles]
    signs = [f[0] for f in frames]

    @lru_cache(maxsize=None)
    def edges(i,j):
        return bow.polyline(curves[i],curves[j],h0,h1)

    @lru_cache(maxsize=None)
    def rows(i,j):
        return {bow.inequality(u,v,signs[i]-signs[j]) for u,v in edges(i,j)}

    first = brackets["cases"][plan["uniform_reference_mm"]]["pair_order_projections"]
    for card in first:
        choices = [tuple(p) for p in card["pairs"]]
        if choices == decisive:
            require(card["status"] == "bounded","retained orientation")
        else:
            relaxed = {(a,b,c-2*uniform) for pair in choices for a,b,c in rows(*pair)}
            require(bow.project(sorted(relaxed),cap)["status"] == "excluded","opposite weak directions excluded")
    extra, = (c for c in exact["zero_translation"]["assessments"] if c["pair"] == plan["higher_load_pair"])
    directions = [projected(c,[*decisive,tuple(c["tested_order"])],rows,pitch,cap) for c in extra["directions"]]
    winner,reverse = sorted(directions,key=lambda v:v["fraction_threshold"])
    r = winner["fraction_threshold"]
    require(r < guard < reverse["fraction_threshold"],"reverse direction and tie excluded at threshold")
    upper = winner["bounds"]["upper"]
    q = upper["intercept"]+upper["slope"]*r
    binding = next(t for t in upper["chosen_terms"] if t["row"][0] != 0)
    a,b,c = binding["row"]
    h = (r*binding["pitch_sum_mm"]-b*q-c)/a
    require(abs(q) <= cap,"same edge bow cap")
    reference = Q(plan["reference_reading_fraction"])
    chains = chain_demands(orders,edges,signs,h,q,pitch,reference)
    worst = max(v["exact_required_fraction"] for v in chains.values())
    return marker | {"frames": frames,"pitch_rows": records,"clock": clock,"decisive_orders": decisive,
                     "ordering_guard_fraction": guard,"lifted_directions": directions,
                     "lower_pitch_fraction": r,"upper_infimum_bound_pitch_fraction": max(r,worst),
                     "status": "exact_open_infimum" if worst <= r else "bracketed",
                     "static_tilt_mm": h,"static_edge_bow_mm": q,"phases": chains,
                     "boundary_minmax_mm": [r*min(pitch),r*max(pitch)]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(),"fresh exported grid study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned exported grid freeze")
    marker = {"study": method["study"],"freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,calculate(*inputs,marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256,"pinned exported grid study")
    if args.action == "replay":
        require(encoded(calculate(*inputs,marker)) == STUDY.read_bytes(),"byte-identical exported grid replay")
        print(digest(STUDY))
    else:
        from audit_grid import audit
        sys.stdout.buffer.write(encoded(audit(*inputs,load(STUDY),marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
