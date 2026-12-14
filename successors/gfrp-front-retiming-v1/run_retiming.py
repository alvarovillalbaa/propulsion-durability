"""Certify directional, within-phase monotone retiming of GFRP fronts."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("gfrp-front-affine-history-v1")
RECEIPT = OWNER/"docs/results/2026/12-03/gfrp-front-affine-history-verification.json"
FREEZE = HERE/"freeze.json"
RESULT = HERE/"results/study.json"

sys.path.insert(0,str(PREVIOUS))
import run_history as prior
from run_history import admit, claim, crop, digest, encoded, load, read, require


def bind():
    plan = load(HERE/"protocol.json")
    parent = load(RECEIPT)
    pin = plan["affine_history_receipt_sha256"]
    require(pin == digest(RECEIPT) and parent["status"] == parent["independent_audit"]["status"] == "PASS"
            and parent["byte_identical_replay"] and parent["gitless"],"accepted affine history")
    paths = parent["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin} | plan["kernel_sha256"]
    for name,pin in paths.items():
        p = OWNER/name
        require(p.is_relative_to(OWNER) and p.resolve() == p and digest(p) == pin,"confined exact input")
    old,science,frames,_,method = prior.bind()
    require(load(prior.FREEZE) == method and digest(prior.FREEZE) == parent["freeze_sha256"]
            and digest(prior.RESULT) == parent["study_sha256"],"same frozen shape history")
    names = ("README.md","protocol.json","run_retiming.py","fit.py","audit_retiming.py")
    freeze = {"study":plan["study"],"source_sha256":paths,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,old,science,frames,load(prior.RESULT),freeze


def knots(P,A,B,origin,scale):
    shared = sorted(set(P.positions)|set(A.positions)|set(B.positions))
    out = []
    for y in shared:
        earlier = A.at(y)
        out.append(((y-origin)/scale,earlier-P.at(y),B.at(y)-earlier))
    return out


def clock_time(row,frames):
    a,b = (frames[i][1] for i in row["target_interval"])
    return a+(b-a)*row["fit"]["point"]["weight"]


def choose_order(plan,frames,geometry,catalogue,choices,cap):
    from fit import solve

    gap = Q(plan["ordered_time_minimum_gap_cycles"])
    times = [clock_time(row,frames) for row in choices]
    if all(b-a >= gap for a,b in pairwise(times)):
        return {"status":"attained","mode":"independent_optima","matches":[{"target_interval":r["target_interval"],"target_cycle":t}
                                                                                  for r,t in zip(choices,times,strict=True)]}
    ordered = []
    for alternatives,table in zip(catalogue,geometry,strict=True):
        step = None
        for row,points in zip(alternatives,table,strict=True):
            a,b = (frames[i][1] for i in row["target_interval"])
            lower = max(Q(0),(ordered[-1]["target_cycle"]+gap-a)/(b-a)) if ordered else Q(0)
            local = row["fit"]["point"]
            if lower > 1 or local["error"] > cap:
                continue
            probe = None
            if local["weight"] < lower:
                probe = solve(plan,points,start=lower)
                if probe["status"] != "certified":
                    return {"status":"unresolved","mode":"ordered_feasibility","matches":ordered,"failure":probe}
                if probe["point"]["error"] > cap:
                    continue
            fit = solve(plan,points,start=lower,cap=cap)
            if fit["status"] != "certified":
                return {"status":"unresolved","mode":"ordered_earliest","matches":ordered,"failure":fit}
            step = {"target_interval":row["target_interval"],"fit":fit,"lower_weight":lower,
                    "cap_mm":cap,"target_cycle":a+(b-a)*fit["point"]["weight"]}
            break
        if step is None:
            return {"status":"unresolved","mode":"no_chain_at_lower_bound","matches":ordered}
        ordered.append(step)
    return {"status":"attained","mode":"earliest_feasible","matches":ordered}


def build(plan,old,science,frames,baseline,marker):
    from fit import solve

    paths = admit(science)
    curves = [read(paths[old["specimens"][number]][cycle],False) for number,cycle,_ in frames]
    origin = Q(plan["tilt_origin_mm"])
    scale = Q(plan["tilt_report_baseline_mm"])
    windows = {}
    for window,(lo,hi) in old["shape_windows_mm"].items():
        cut = [crop(p,Q(lo),Q(hi)) for p in curves]
        alternatives = {}
        for src,tar in plan["directions"]:
            direction = src+"_to_"+tar
            a,b = (8*old["specimens"].index(specimen) for specimen in (src,tar))
            phases = {}
            alternatives[direction] = phases
            for phase,(first,last) in old["phases"].items():
                times = list(pairwise(range(b+first,b+last)))
                ids = list(range(a+first,a+last))
                catalogue, geometry = [],[]
                for source in ids:
                    local = [knots(cut[source],cut[left],cut[right],origin,scale) for left,right in times]
                    geometry.append(local)
                    catalogue.append([{"target_interval":[left,right],"knots":len(data),"fit":solve(plan,data)}
                                      for (left,right),data in zip(times,local,strict=True)])
                ordinal = max(Q(baseline["windows"][window]["individual"][f"checkpoint_{i+1}"]["halfwidth_mm"])
                              for i in range(first,last))
                phases[phase] = {"source_frames":ids,"segment_fits":catalogue,"ordinal_bound_mm":ordinal,"status":"unresolved"}
                if any(c["fit"]["status"] != "certified" for row in catalogue for c in row):
                    continue
                choices = [min(row,key=lambda c:(c["fit"]["point"]["error"],clock_time(c,frames))) for row in catalogue]
                cap = max(c["fit"]["point"]["error"] for c in choices)
                order = choose_order(plan,frames,geometry,catalogue,choices,cap)
                require(cap <= ordinal,"continuous model includes ordinal times")
                phases[phase].update({"standalone_lower_mm":cap,"independent_targets_cycles":[clock_time(c,frames) for c in choices],
                                      "ordered":order,"status":"exact_ordered" if order["status"] == "attained" else "unresolved"})
        windows[window] = alternatives
    return marker|{"frames":frames,"windows":windows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        require(not RESULT.parent.exists(),"fresh GFRP retiming study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned GFRP retiming method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first,marker)
        claim(RESULT,build(*inputs,marker))
        print(digest(RESULT))
        return
    require(load(first) == marker and digest(RESULT) == args.study_sha256,"pinned GFRP retiming outcome")
    if args.action == "replay":
        require(encoded(build(*inputs,marker)) == RESULT.read_bytes(),"byte-identical retiming replay")
        print(digest(RESULT))
    else:
        from audit_retiming import audit
        sys.stdout.buffer.write(encoded(audit(prior.BENCHMARK,*inputs,load(RESULT),marker)|{"study_sha256":digest(RESULT)}))


if __name__ == "__main__":
    main()
