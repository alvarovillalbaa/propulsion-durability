"""Check conditional front envelopes by direct cones and exact parabolas."""

import argparse
from fractions import Fraction as Q
from itertools import accumulate, pairwise, product
import json

from run_joint import HERE, bind, digest, encode, frozen, need, read


def direct_bounds(rows, which, width, fit, noise, radius, drift, retreat, saved):
    k = (fit[0] + fit[1]) / 2
    d = fit[2]
    lower = max(-radius - i*drift for i in range(len(rows)))
    upper = min(radius - i*drift for i in range(len(rows)))
    if lower > upper:
        need(saved == {"status": "empty_shift_domain"}, "empty whole-prefix shift support")
        return
    need(list(map(Q, saved["shift_interval_mm"])) == [lower,upper], "exact common shift interval")
    refusals = {}
    for i,j in product(which, repeat=2):
        if i <= j:
            for a,b in product(range(len(rows[i])), range(len(rows[j]))):
                x, u = rows[i][a]
                y, v = rows[j][b]
                gap = u-noise - (v+noise + k*abs(y-x) + (d if y != x else 0))
                if gap > 0:
                    refusals[i,j,a,b] = gap
    if refusals:
        witness = saved["conflict"]
        key = tuple(witness[name] for name in ("earlier", "later", "lower_probe", "upper_probe"))
        need(saved["status"] == "incompatible_fronts" and key in refusals and
             Q(witness["excess_mm"]) == refusals[key], "independent conflicting observation pair")
        return
    need(saved["status"] == "bounded", "full prefix is compatible")
    left, right = -upper, width-lower
    points = tuple(v for i in which for v in rows[i])
    inputs = ((points, 1), (points, -1), (rows[0], 1), (rows[-1], -1))

    def switches(samples, sign):
        edges = sorted({left, right, *(x for x,_ in samples)})
        cuts = set(edges)
        for a,b in pairwise(edges):
            increases = [(sign*y - k*x) for x,y in samples if x >= b]
            decreases = [(sign*y + k*x) for x,y in samples if x <= a]
            if increases and decreases and k:
                q = (max(decreases)-max(increases))/(2*k)
                if a < q < b:
                    cuts.add(q)
        return cuts

    def value(contract, x):
        samples, sign = contract
        return max(sign*h - k*abs(s-x) for s,h in samples) - noise-d

    def calculate(coordinates, top, minimum):
        knots = sorted(set().union(*(switches(*c) for c in coordinates)))

        def off_probe(x):
            return top * sum(value(c,x) for c in coordinates)

        if minimum:
            additions = []
            for a,b in pairwise(knots):
                p,q = off_probe(a),off_probe(b)
                if p*q < 0:
                    additions.append((a*q-b*p)/(q-p))
            knots = sorted({*knots, *additions})

        def objective(s):
            xs = [-s, *(x for x in knots if -s < x < width-s), width-s]
            values = [max(Q(0), off_probe(t)) if minimum else off_probe(t) for t in xs]
            return sum((b-a)*(p+q)/2 for (a,b),(p,q) in zip(pairwise(xs), pairwise(values), strict=True))

        cuts = sorted({lower,upper,*(z for x in knots for z in (-x,width-x) if lower < z < upper)})
        candidates = [(objective(x),x) for x in cuts]
        for a,b in pairwise(cuts):
            p,m,r = objective(a),objective((a+b)/2),objective(b)
            curve = 2*(p+r-2*m)
            linear = r-p-curve
            if curve and 0 < (t := -linear/(2*curve)) < 1:
                candidates.append((p + t*(linear + t*curve), a+t*(b-a)))
        best = (min if minimum else max)(v for v,_ in candidates)
        witness = Q(saved["lower_initial_shift_mm" if minimum else "upper_initial_shift_mm"])
        need(lower <= witness <= upper and objective(witness) == best, "exact independent integral and attaining shift")
        return best - (len(rows)-1)*retreat*width

    expected = [calculate(inputs[:2], 1, True), calculate(inputs[2:], -1, False)]
    need(list(map(Q, saved["area_interval_mm2"])) == expected, "sharp conditional projected area endpoints")


def check(plan, pin, bound, result):
    (design, sites, fit, _, pairs), parent, body = bound
    width, noise, radius = (Q(design[k]) for k in ("span_mm","axial_error_mm","primary_radius_mm"))
    adjacent = pairs[:-1]
    curves = [a[2] for a in adjacent] + [adjacent[-1][3]]
    cycles = [a[0][1] for a in adjacent] + [adjacent[-1][1][1]]
    measure = list(accumulate((x[4] for x in adjacent), initial=Q(0)))
    header = {k: v for k,v in result.items() if k != "by_drift"}
    expected = {"kind": "joint_projected_area_prefix_hulls", "version": plan["version"], "freeze_sha256": pin,
                "paired_artifact_sha256": body, "dataset_doi": parent["dataset_doi"], "evidence_use": "research_only",
                "specimen": "DEM_02", "moment_Nm": 50, "span_mm": width, "area_unit": "mm2", "clock_unit": "cycle",
                "cycles": cycles, "probe_sites_mm": sites, "fit_rise_fall_diameter": fit, "camera_radius_mm": radius,
                "axial_error_mm": noise, "retreat_per_transition_mm": parent["retreat_per_transition_mm"]}
    need(encode(header) == encode(expected), "exact research-only header without archived labels")
    need(set(result["by_drift"]) == set(plan["linear_drift_mm_per_transition"]), "registered fixed rates")
    covered = checks = 0
    tilt = (fit[0]-fit[1])/2
    for rate, by_retreat in result["by_drift"].items():
        drift = Q(rate)
        need(set(by_retreat) == set(parent["retreat_per_transition_mm"]), "complete retreat grid")
        for label, records in by_retreat.items():
            retreat = Q(label)
            need([r["issue_cycle"] for r in records] == cycles[1:], "all observed prefixes in order")
            for j, record in enumerate(records,1):
                rows = [tuple((p+i*drift, curve.at(p)+i*retreat-tilt*(p+i*drift)) for p in sites)
                        for i,curve in enumerate(curves[:j+1])]
                for branch, which in (("endpoint",[0,j]), ("joint",list(range(j+1)))):
                    saved = record[branch]
                    direct_bounds(rows, which, width, fit, noise, radius, drift, retreat, saved)
                    checks += 1
                    if branch == "joint" and drift == 0:
                        l,h = map(Q, saved["area_interval_mm2"])
                        need(l <= measure[j] <= h, "nominal source area coverage")
                        covered += 1
    return {"independent_hull_checks": checks, "nominal_reference_areas_covered": covered}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256",required=True)
    pin = parser.parse_args().freeze_sha256
    plan = read(HERE/"protocol.json")
    frozen(plan,pin)
    result = HERE/"results/prefix-bounds.json"
    need(read(result.with_name("first-attempt.json")) == {"exclusive": True,"freeze_sha256": pin}, "same exclusive attempt")
    counts = check(plan,pin,bind(plan),read(result))
    print(json.dumps({"status": "PASS", "prefix_bounds_sha256": digest(result), **counts}))


if __name__ == "__main__":
    main()
