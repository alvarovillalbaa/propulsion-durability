"""Audit explicit witnesses, continuous lower bounds and archive unions."""

from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, pairwise
import json
import sys

from study import AREA, HERE, bind, encoded, load, module, require


def cost(coords, span):
    return 2*coords[0]**2+sum((q-p)**2 for p,q in pairwise(coords))+2*(span-coords[-1])**2


def lower_certificate(card):
    weights = list(map(Q, card["weights"]))
    drops = card["omitted_position_pairs_zero_indexed"]
    orig = list(map(Q, card["unconstrained_stationary_coordinates_per_span"]))
    objective = lambda values: sum(w*cost([x for i,x in enumerate(values) if i not in omit],1)/2 for w,omit in zip(weights,drops,strict=True))
    require(sum(weights)==1 and min(weights)>=0, "lower objective is a convex mixture")
    for i in range(len(orig)):
        a,b = orig.copy(),orig.copy()
        a[i] -= 1
        b[i] += 1
        require(objective(a)==objective(b),"exact stationary derivative of the quadratic")
    answer = objective(orig)
    require(answer == Q(card["geometric_lower_bound_per_span_squared"]) > Q(1,6), "global exclusion of six sites")
    return answer


def full_grid(count, missing, span, spacing):
    survivor = list(combinations(range(count),count-missing))
    candidates = 0
    best = None
    for lower in combinations(range(0,span,2),count//2):
        x = lower + (span,) + tuple(2*span-a for a in reversed(lower))
        if min(b-a for a,b in pairwise(x)) < 2*spacing:
            continue
        value = max(cost([x[j] for j in selection],2*span) for selection in survivor)
        candidates += 1
        if best is None or (value,x) < best:
            best = value,x
    return Q(best[0],8),[Q(x,2) for x in best[1]],candidates


def merged(bands):
    endpoints = sorted(bands)
    if not endpoints:
        return []
    chain = [list(endpoints[0])]
    for a,b in endpoints[1:]:
        prior = chain[-1]
        if a <= prior[1]:
            prior[1] = max(prior[1],b)
        else:
            chain.append([a,b])
    return chain


def independent_readings(coords, readings, width, fit, band, trusted):
    empty = None
    if len(trusted) != len(coords):
        empty, = set(range(len(coords))) - set(trusted)
    return band(tuple(x for j,x in enumerate(coords) if j!=empty),
                tuple(v for j,v in enumerate(readings) if j!=empty),width,*fit)


def replay(coords, values, width, fit, band):
    count = len(coords)
    indices = tuple(range(count))
    products = []
    for pattern in ("zero","alternating"):
        perturbation = [(fit[-1] if i % 2 == 0 else -fit[-1]) if pattern == "alternating" else 0 for i in indices]
        observations = [x+u for x,u in zip(values,perturbation)]
        for bad,delta in [(None,0),*((j,k) for j in indices for k in (-10,-1,1,10))]:
            reported = [y+(delta if i==bad else 0) for i,y in enumerate(observations)]
            nominal = band(coords,reported,width,*fit)
            options = {}
            for omitted in indices:
                selected = tuple(k for k in indices if k!=omitted)
                value = independent_readings(coords,reported,width,fit,band,selected)
                if value is not None:
                    options[omitted] = value
            products.append({"pattern":pattern,"bad_index":bad,"offset_mm":delta,"possible_omissions":list(options),
                             "union_mm2":merged(options.values()),"all_reports_mm2":nominal,
                             "known_position_mm2":nominal if bad is None else options.get(bad)})
    return products


def check_witness(card, coords, width, fit, sharp):
    rise,fall,diameter,error = fit
    reports = list(map(Q,card["reports_mm"]))
    first,second = card["shared_omissions"]
    shared = [x for i,x in enumerate(coords) if i not in (first,second)]
    convergence = []
    for result in card["front_examples"]:
        data = [tuple(map(Q,row)) for row in result["knots"]]
        require(data[0][0]==0 and data[-1][0]==width, "entire continuous proof domain")
        area = Q(0)
        for a,b in pairwise(data):
            step = b[0]-a[0]
            require(step>0 and all(-fall*step <= b[j]-a[j] <= rise*step for j in (1,2)),"passive-directional trend limits")
            area += step*((b[4]-b[3])+(a[4]-a[3]))/2
        require(all(abs(row[1]-row[3])<=diameter/2 and abs(row[2]-row[4])<=diameter/2 for row in data),"piecewise-linear raw discrepancies")
        table = {row[0]:row for row in data}
        require(all(i==second or abs(table[x][3]-reports[i])<=error for i,x in enumerate(coords)) and
                all(i==first or abs(table[x][4]-reports[i])<=error for i,x in enumerate(coords)),"same report admits both raw fronts")
        epsilon = Q(result["epsilon_mm"])
        neighborhoods = sum(1 if 0<x<width else Q(1,2) for x in shared)
        require(area == Q(result["raw_area_separation_mm2"]) == sharp-2*diameter*epsilon*neighborhoods,
                "explicit inner example approaches the sharp envelope at the exact rate")
        convergence.append(area)
    require(convergence==sorted(convergence),"shrinking neighborhoods approach the limit")
    return len(convergence)


def check_frame(saved, cards, truth):
    def includes(interval):
        return interval is not None and interval[0] <= truth <= interval[1]

    require(sha256(encoded(cards)).hexdigest()==saved["digest_sha256"],"exact independent fault, report and union digest")
    for arm, want_bad in (("controls",False),("injection",True)):
        cases = [r for r in cards if (r["bad_index"] is not None)==want_bad]
        union = [r["union_mm2"] for r in cases if r["union_mm2"]]
        record = {"cases":len(cases),"unknown_bounded":len(union),
                  "unknown_covered":sum(any(includes(x) for x in intervals) for intervals in union),
                  "unknown_disconnected":sum(len(x)>1 for x in union),
                  "all_reports_covered":sum(includes(case["all_reports_mm2"]) for case in cases),
                  "known_position_covered":sum(includes(case["known_position_mm2"]) for case in cases),
                  "maximum_unknown_width_mm2":max((x[-1][1]-x[0][0] for x in union),default=None)}
        if record["maximum_unknown_width_mm2"] is not None:
            record["maximum_unknown_width_mm2"] = str(record["maximum_unknown_width_mm2"])
        require(record==saved[arm],"independent coverage and widths")


def main():
    plan = load(HERE/"protocol.json")
    result = load(HERE/"results/study.json")
    parent, source, bench, prior, _, _ = bind(plan)
    sys.path.insert(0,str(AREA))
    try:
        direct = module("independent_area_integral",AREA/"audit.py").extrema
    finally:
        sys.path.pop(0)
    width = plan["span_mm"]
    frames, rows = parent.read_archive(source,bench,Q(width))
    require(rows==result["source_rows"],"unchanged optical archive rows")
    require(width**2*lower_certificate(plan["six_site_certificate"])==Q(result["geometry"]["six_site_lower_bound_mm2"]),"continuous count certificate")
    searched = readings = witnesses = 0
    for key, size, missing in (("one_known_loss_grid_5",5,1),("one_unknown_fault_grid_7",7,2)):
        optimum, sites, count = full_grid(size,missing,width,plan["minimum_spacing_mm"])
        design = result["layouts"][key]
        require(optimum==Q(design[f"{missing}_omission"]["gap_cost_mm2"]) and sites==list(map(Q,design["sites_mm"])) and
                count==design["considered_layouts"],"exhaustive independent grid minimum")
        searched += count
    for fold, result_fold in result["folds"].items():
        fit = tuple(map(Q,result_fold["fits"]))
        for label, design in result_fold["designs"].items():
            coords = tuple(map(Q,result["layouts"][label]["sites_mm"]))
            penalties = [cost(xs,width)/2 for xs in combinations(coords,len(coords)-2)]
            p,m,d,e = fit
            sharp = 2*(d+e)*width+(p+m)*max(penalties)/2
            require(sharp==Q(design["unknown_fault_sharp_width_mm2"]),"independent geometric upper bound")
            witnesses += check_witness(design["witness"],coords,width,fit,sharp)
            require([x["target"] for x in design["profiles"]]==sorted(prior["folds"][fold]["target_profiles"]),"same reserved specimen roles")
            for frame in design["profiles"]:
                shape,truth = frames[tuple(frame["target"])]
                cards = replay(coords,[shape.at(x) for x in coords],Q(width),fit,direct)
                check_frame(frame,cards,truth)
                readings += len(cards)
    print(json.dumps({"status":"PASS","exhaustive_grid_layouts":searched,"reading_patterns":readings,
                      "explicit_continuous_front_witnesses":witnesses,"continuous_six_site_lower_bound":True}))


if __name__=="__main__":
    main()
