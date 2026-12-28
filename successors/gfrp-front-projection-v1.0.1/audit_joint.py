"""Reconstruct joint-coordinate bounds from symmetric polynomial evaluations."""

from fractions import Fraction as Q
from itertools import product

from gray_png import need


def components(coefficients, point):
    u, v = point
    return (coefficients[3]*u + coefficients[4]*v + coefficients[5],
            1 + coefficients[6]*u + coefficients[7]*v)


def enclosure(left, right, u, v, r):
    def values(dx, dy):
        point = u + dx*r, v + dy*r
        a, b = components(left, point)
        c, d = components(right, point)
        return a*d - c*b, b, d

    base = values(0, 0)[0]
    x_plus, x_minus = values(1, 0)[0], values(-1, 0)[0]
    y_plus, y_minus = values(0, 1)[0], values(0, -1)[0]
    corners = {p: values(*p) for p in product((-1, 1), repeat=2)}
    xy = sum(i*j*vals[0] for (i, j), vals in corners.items())/4
    symmetric = abs(x_plus-x_minus)/2 + abs(y_plus-y_minus)/2 + abs(xy)
    squares = ((x_plus+x_minus)/2 - base, (y_plus+y_minus)/2 - base)
    numerator_low = base - symmetric + sum(min(0, s) for s in squares)
    numerator_high = base + symmetric + sum(max(0, s) for s in squares)
    di, dj = [[v[i] for v in corners.values()] for i in (1, 2)]
    need(min(di) > 0 and min(dj) > 0, "audit positive denominators")
    quotients = [n/d for n, d in product((numerator_low, numerator_high), (min(di)*min(dj), max(di)*max(dj)))]
    return min(quotients), max(quotients)


def audit(plan, initial, fid_plan, fid, width, result, marker):
    need(all(result[k] == v for k, v in marker.items()), "audit provenance")
    pair_rows = samples = 0
    for label, frame in initial["frames"].items():
        outcome = result["frames"][label]
        crop = fid_plan["frames"][label+"-late"]["crop_xyxy"]
        scale = fid_plan["input_normalization_px"]
        coeffs = [tuple(Q(v) for v in case["projective"]["maps"][1])
                  for fold in fid["cases"][label]["cases"].values() for case in fold.values()]
        radius = Q(plan["raw_sensitivity_radius_px"], scale)
        anchor = str(plan["anchor_mm"])

        def intervals(row):
            x, y = (Q(v) for v in row["raw_estimate_xy"])
            return [enclosure(first, second, (x-crop[0])/scale, (y-crop[1])/scale, radius)
                    for i, first in enumerate(coeffs) for second in coeffs[i+1:]]

        baseline = intervals(frame["sampled_rows"][anchor])
        need(len(baseline) == outcome["pair_count"] == 15, "audit all six map pairs")
        checked = {}
        for key, row in frame["sampled_rows"].items():
            axial = intervals(row)
            aligned = [(low-b, high-a) for (a, b), (low, high) in zip(baseline, axial, strict=True)]
            pairs = {"axial": axial, "aligned": aligned if key != anchor else [(0, 0)]}
            checked[key] = {}
            for name, bounds in pairs.items():
                lower = max(lo if lo > 0 else -hi if hi < 0 else 0 for lo, hi in bounds)
                upper = max(max(-lo, hi) for lo, hi in bounds)
                need([lower, upper] == list(map(Q, outcome["sampled_rows_in_squares"][key][name])), "audit sample enclosure")
                checked[key][name] = lower, upper
            pair_rows += len(axial)
            samples += 1
        need(set(checked) == set(outcome["sampled_rows_in_squares"]), "audit exact sample inventory")
        pitch = tuple(map(Q, width["specimens"][label]["full_pitch_range_mm"]))
        need(Q(outcome["front_threshold_mm"]) == Q(frame["front_threshold_mm"]), "audit same threshold")
        for name, maximum in outcome["maxima"].items():
            for i, (loc, bound) in enumerate(zip(maximum["bound_locations_mm"], maximum["interval_mm"], strict=True)):
                extremum = max(v[name][i] for v in checked.values())
                need(checked[str(loc)][name][i] == extremum and Q(bound) == extremum*pitch[i], "audit scaled maximum")
    return {"status": "PASS", "sampled_front_rows": samples, "pairwise_location_enclosures": pair_rows}
