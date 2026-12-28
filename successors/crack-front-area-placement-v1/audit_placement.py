"""Recompute all shift cases by direct integration at the actual vertex sites."""

from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, pairwise, product
import json
import sys

from run_placement import HERE, PARENT, bind, digest, encode, need, read


def polytope(radius,drift):
    faces = ((1,0,radius),(-1,0,radius),(0,1,radius),(0,-1,radius),(1,-1,drift),(-1,1,drift))
    hits = set()
    for (a,b,c),(d,e,f) in combinations(faces,2):
        divisor = a*e-b*d
        if divisor:
            x,y = (c*e-b*f)/divisor,(a*f-c*d)/divisor
            if all(i*x+j*y<=limit for i,j,limit in faces):
                hits.add((x,y))
    return hits


def reconstructed(sites,width,fit,eps,early,late,pts,admit,integrate):
    p,m,d = fit
    s,k = (p-m)/2,(p+m)/2
    shift = s*width**2/2
    pad = width*(d+eps)
    chosen = tuple(sorted(set(pair for vertex in pts.values() for pair in vertex)))
    images = []
    for j,values in enumerate((early,late)):
        lookup = {}
        for delta in {xy[j] for xy in chosen}:
            translated = tuple(x+delta for x in sites)
            if admit(translated,width,fit,values,Q(0),eps)!=(0,0):
                lookup[delta] = None
            else:
                lower = integrate(translated,width,k,values,s,-1,Q(0))[0]
                upper = integrate(translated,width,k,values,s,1,Q(0))[0]
                lookup[delta] = shift-pad-lower,shift+pad+upper
        images.append(lookup)
    arms = {}
    for label,vertices in pts.items():
        rows = [(images[0][x],images[1][y]) for x,y in vertices]
        if any(a is None or b is None for a,b in rows):
            need(all(a is None or b is None for a,b in rows),"uniform shift preserves reading feasibility")
            arms[label] = None
        else:
            arms[label] = min(b[0]-a[1] for a,b in rows),max(b[1]-a[0] for a,b in rows)
    return arms,sum(map(len,images))


def check_summary(observed,cases,truth,arms):
    for name in arms:
        verified = {k:0 for k in ("admitted","nonadmitted","covered","bounded","width_sum_mm2","positive_lower",
                                 "matched_independent","reduction_sum_vs_independent_mm2")}
        verified |= {"contradiction_cases":[],"miss_cases":[]}
        for row in cases:
            available = row["intervals_mm2"]
            if name not in available:
                verified["nonadmitted"] += 1
                continue
            verified["admitted"] += 1
            identity = [row["pattern"],*row["shift_mm"]]
            if available[name] is None:
                verified["contradiction_cases"].append(identity)
                continue
            a,b = available[name]
            width = b-a
            verified["bounded"] += 1
            verified["width_sum_mm2"] += width
            verified["positive_lower"] += a>0
            if a<=truth<=b:
                verified["covered"] += 1
            else:
                verified["miss_cases"].append(identity)
            if available["independent"] is not None:
                x,y = available["independent"]
                verified["matched_independent"] += 1
                verified["reduction_sum_vs_independent_mm2"] += y-x-width
        need(observed[name]==json.loads(encode(verified)),"independent count and matched width readback")


def main():
    design = read(HERE/"protocol.json")
    report = read(HERE/"results/study.json")
    need(digest(HERE/"freeze.json")==report["freeze_sha256"],"same frozen placement study")
    (source,(plan,benchmark,_),prior),pairing = bind(design)
    sys.path.insert(0,str(PARENT))
    try:
        from audit_registration import admissible, integrate_at
    finally:
        sys.path.pop(0)
    span,noise = Q(design["span_mm"]),Q(design["axial_error_mm"])
    archive,rows = source.read_archive(plan,benchmark,span)
    need(rows==report["source_rows"],"full coordinate archive")
    groups = cases = projections = 0
    for name,fold in prior["folds"].items():
        layout = fold["designs"]["area_fit_center_sites"]
        sites = tuple(map(Q,layout["sites_mm"]))
        fit = tuple(map(Q,layout["fit_rise_fall_diameter"]))
        originals = layout["by_axial_error"][design["axial_error_mm"]]["cases"]
        from_source = [tuple(x["target"]) for x in originals]
        saved = report["folds"][name]
        parent = pairing["folds"][name]
        for record,(a,b),baseline in zip([*saved["adjacent"],saved["first_to_last"]],
                [*pairwise(from_source),(from_source[0],from_source[-1])],
                [*parent["adjacent"],parent["first_to_last"]],strict=True):
            need(record["earlier"]==list(a) and record["later"]==list(b) and record["front_members"]==baseline["front_members"],
                 "same pairs with frozen shape membership")
            before,after = archive[a][0],archive[b][0]
            true = archive[b][1]-archive[a][1]
            need(Q(record["true_change_mm2"])==true,"same projected source difference")
            for value,card in record["radii_mm"].items():
                r = Q(value)
                permissible = r*Q(design["drift_cap_per_radius"])
                shifts = sorted({Q(x)*r for x in design["shifts_per_radius"]})
                common = {"as_commanded":{(Q(0),Q(0))},"independent":polytope(r,2*r)}
                found = []
                for pattern,u,v in product(("zero","alternating"),shifts,shifts):
                    errors = [Q(0)]*len(sites) if pattern=="zero" else [noise if i%2==0 else -noise for i in range(len(sites))]
                    earlier = tuple(before.at(t+u)+err for t,err in zip(sites,errors,strict=True))
                    later = tuple(after.at(t+v)-err for t,err in zip(sites,errors,strict=True))
                    vertices = {**common,"known_positions":{(u,v)}}
                    if abs(u-v)<=permissible:
                        vertices["bounded_drift"] = polytope(r,permissible)
                    if u==v:
                        vertices["shared"] = polytope(r,Q(0))
                    intervals,checks = reconstructed(sites,span,fit,noise,earlier,later,vertices,admissible,integrate_at)
                    projections += checks
                    found.append({"pattern":pattern,"shift_mm":(u,v),"intervals_mm2":intervals})
                    if pattern=="zero" and u==v==0:
                        need(json.loads(encode(intervals))==card["nominal_intervals_mm2"],"same nominal intervals")
                        a0,a1 = intervals["as_commanded"],intervals["shared"]
                        width = None if a0 is None else a1[1]-a1[0]-a0[1]+a0[0]
                        floor = 2*(fit[0]+fit[1])*r*r
                        need(json.loads(encode(width))==card["nominal_shared_widening_mm2"] and
                             Q(card["shared_quadratic_floor_mm2"])==floor and (width is None or width>=floor),
                             "exact shared-shift widening and quadratic floor")
                need(len(found)==card["scenarios"] and sha256(encode(found)).hexdigest()==card["all_scenarios_sha256"],
                     "every reconstructed scenario interval reproduces exactly")
                check_summary(card["summary"],found,true,design["arms"])
                cases += len(found)
                groups += 1
    primary = {}
    high = report["folds"]["40_to_50_Nm"]["adjacent"]
    for name in ("shared","bounded_drift"):
        arm = [r["radii_mm"][design["primary_radius_mm"]]["summary"][name] for r in high]
        n = sum(x["matched_independent"] for x in arm)
        primary[name] = {"admitted":sum(x["admitted"] for x in arm),"covered":sum(x["covered"] for x in arm),
                         "mean_reduction_vs_independent_mm2":sum(Q(x["reduction_sum_vs_independent_mm2"]) for x in arm)/n}
    met = all(o["covered"]==o["admitted"] and o["mean_reduction_vs_independent_mm2"]>0 for o in primary.values())
    need(report["primary"]==json.loads(encode({"radius_mm":design["primary_radius_mm"],"coupled_arms":primary,"criterion_met":met}))
         and groups==64,"full pair matrix and primary endpoint")
    print(json.dumps({"status":"PASS","independent_pair_radius_groups":groups,"independent_shift_scenarios":cases,
                      "single_frame_projections":projections,"source_rows":rows}))


if __name__=="__main__":
    main()
