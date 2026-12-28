"""Check the registered areas by directed affine line intersections."""

from bisect import bisect_left
from fractions import Fraction as Q
from itertools import combinations, pairwise, product
import json

from run import HERE, bind, load, read_archive, require


def extrema(sites, values, span, p, m, d, e):
    if any(not -m * (b-a) - d - 2*e <= v-u <= p * (b-a) + d + 2*e
           for (a, u), (b, v) in combinations(zip(sites, values), 2)):
        return None

    def integrate(readings, rise, fall):
        total = Q(0)
        for x, y in pairwise(sorted({Q(0), span, *sites})):
            lines = [(rise, v - rise * a) if a <= x else (-fall, v + fall * a) for a, v in zip(sites, readings)]
            breaks = {x, y}
            for (a, b), (c, d) in combinations(lines, 2):
                if a != c and x < (d-b) / (a-c) < y:
                    breaks.add((d-b) / (a-c))
            for lo, hi in pairwise(sorted(breaks)):
                value = min(a * (lo + hi) / 2 + b for a, b in lines)
                total += (hi-lo) * value
        return total

    return (-integrate([-v for v in values], m, p) - (d+e)*span,
            integrate(values, p, m) + (d+e)*span)


def minimum_slope(raw, diameter):
    values = sorted((Q(defect), Q(slope)) for slope, defect in raw)
    idx = bisect_left([x for x, _ in values], diameter)
    if idx == len(values):
        return Q(0)
    y, q = values[idx]
    if y == diameter:
        return q
    x, p = values[idx - 1]
    return ((y - diameter) * p + (diameter - x) * q) / (y - x)


def main():
    plan = load(HERE / "protocol.json")
    result = load(HERE / "results/study.json")
    source, bench, parent = bind(plan)
    span = Q(plan["resample_span_mm"])
    frames, _ = read_archive(source, bench, span)
    cases = corners = widths = candidates = 0
    cover = result["folds"]
    require(cover.keys() == parent["folds"].keys(), "same independent specimen folds")
    for name, item in cover.items():
        upstream = parent["folds"][name]
        rise, fall = (upstream[f"{key}_frontier"] for key in ("rise", "fall"))
        diameters = sorted({Q(row[1]) for row in rise + fall})
        trials = []
        for diameter in diameters:
            p, m = minimum_slope(rise, diameter), minimum_slope(fall, diameter)
            trials.append((2*diameter*span + (p+m)*span**2/(4*plan["probe_count"]), diameter, p, m))
        require([tuple(map(Q, row)) for row in item["candidate_width_diameter_rise_fall"]] == trials,
                "every frozen donor breakpoint independently scored")
        candidates += len(trials)
        _, d, p, m = min(trials)
        require(list(map(Q, item["designs"]["area_fit_center_sites"]["fit_rise_fall_diameter"])) == [p, m, d], "global area minimum")
        for design in item["designs"].values():
            sites = tuple(map(Q, design["sites_mm"]))
            p, m, d = map(Q, design["fit_rise_fall_diameter"])
            for radius, band in design["by_axial_error"].items():
                e = Q(radius)
                flat = [(p-m)*x/2 for x in sites]
                lo, hi = extrema(sites, flat, span, p, m, d, e)
                require(Q(band["sharp_width_mm2"]) == hi-lo, "sharp width from an independent area witness")
                widths += 1
                require([row["target"] for row in band["cases"]] == sorted(upstream["target_profiles"]), "complete reserved roles")
                for row in band["cases"]:
                    curve, area = frames[tuple(row["target"])]
                    readings = [curve.at(x) for x in sites]
                    require(area == Q(row["area_mm2"]) and readings == list(map(Q, row["readings_mm"])), "archived integral and probes")
                    observed = extrema(sites, readings, span, p, m, d, e)
                    baseline = row["nominal_bounds_mm2"]
                    require(observed == (tuple(map(Q, baseline)) if baseline is not None else None), "nominal directed integration")
                    offsets = (-e, e) if e else (e,)
                    boxes = [extrema(sites, [v + a for v, a in zip(readings, pattern)], span, p, m, d, e)
                             for pattern in product(offsets, repeat=len(sites))]
                    require(row["all_error_vectors_consistent"] == all(z is not None for z in boxes) and
                            row["all_error_vectors_cover"] == all(z is not None and z[0] <= area <= z[1] for z in boxes),
                            "independent error-corner coverage")
                    cases += 1
                    corners += len(boxes)
                require(band["robust_coverage"] == sum(r["all_error_vectors_cover"] for r in band["cases"]), "coverage summary")
    print(json.dumps({"status": "PASS", "frontier_candidates": candidates, "nominal_intervals": cases,
                      "distinct_error_corners": corners, "width_witnesses": widths}))


if __name__ == "__main__":
    main()
