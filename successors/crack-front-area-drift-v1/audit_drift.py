"""Independently check feasibility, quadratic integrals and selected shifts."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, pairwise, product
import json
import sys

from relative import value
from run_drift import HERE, PARENT, bind, digest, encode, frozen, need, read
from sharp_drift import optimize

sys.path.insert(0, str(PARENT))
from audit_order import certificate, integral
sys.path.pop(0)


def excluded_intervals(sites, early, late, fit, noise, radius, caps):
    rise, fall, diameter = fit
    cuts = {Q(0), *(w for cap in caps for w in (-cap, cap))}
    restrictions = []
    for (x, a), (y, b) in product(zip(sites, early), zip(sites, late)):
        center, excess = x - y, a - b - 2 * noise
        if excess <= 0:
            continue
        if excess <= diameter:
            restrictions.append((center, center, True))
            if abs(center) <= 2 * radius:
                cuts.add(center)
            continue
        need_per_side = excess - diameter
        lo = center - need_per_side / rise if rise else None
        hi = center + need_per_side / fall if fall else None
        restrictions.append((lo, hi, False))
        for limit in (lo, hi):
            if limit is not None and abs(limit) <= 2 * radius:
                cuts.add(limit)
        if abs(center) <= 2 * radius:
            cuts.add(center)

    # The main method also keeps pair coincidences whose constraints are slack.
    cuts.update(x - y for x in sites for y in sites if abs(x - y) <= 2 * radius)

    def allowed(z):
        for a, b, singleton in restrictions:
            if z == a and singleton or not singleton and (a is None or a < z) and (b is None or z < b):
                return False
        return True

    ordered = sorted(cuts)
    return {w for w in ordered if allowed(w)}, [(a, b) for a, b in pairwise(ordered) if allowed((a + b) / 2)]


def interpolate(cell):
    a, b, left, right, lines, _ = cell

    def quadrature(w):
        u, v = value(left, w), value(right, w)
        active = [(s, value(c, w)) for s, c in lines]
        cuts = {u, v}
        for (m, f), (n, g) in combinations(active, 2):
            at = (g - f) / (m - n)
            if u < at < v:
                cuts.add(at)
        samples = [(x, max(m * x + c for m, c in active)) for x in sorted(cuts)]
        return sum((y - x) * (q + p) / 2 for (x, p), (y, q) in pairwise(samples))

    x, y, z = (quadrature(t) for t in (a, (a + b) / 2, b))
    leading = 2 * (z + x - 2 * y) / (b - a) ** 2
    linear = (z - x) / (b - a) - leading * (a + b)
    return x - a * (linear + leading * a), linear, leading


def verify_witnesses(records, sites, before, after, width, fit, noise, caps, radius):
    p, m, d = fit
    slope, tilt = (p + m) / 2, (p - m) / 2
    n = 0
    for label, card in records.items():
        if card["ordered"] is None:
            continue
        for side, index in (("lower", 0), ("upper", 1)):
            x, y = card[f"{side}_shift_mm"]
            need(max(abs(x), abs(y)) <= radius and abs(y - x) <= caps[label], "witness inside translation limits")
            first, last = (tuple(t + z for t in sites) for z in (x, y))
            old = [v - tilt * t for t, v in zip(first, before, strict=True)]
            new = [v - tilt * t for t, v in zip(last, after, strict=True)]
            expected = (integral(first, old, last, new, width, slope, d, noise)[1] if side == "lower" else
                        -integral(last, new, first, old, width, slope, d, noise)[0])
            need(expected == card["ordered"][index], "raw integral at the reported shift extremum")
            later = certificate(first, before, last, after, width, fit, noise)
            need((later["ordered"] is not None) == card[f"{side}_shift_admitted"],
                 "admitted endpoint or open limit identified exactly")
            n += 1
    return n


def group_totals(rows, truth, tag):
    cards = [r["intervals_mm2"][tag] for r in rows if tag in r["intervals_mm2"]]
    old = [card["uncoupled"] for card in cards if card["uncoupled"] is not None]
    new = [card for card in cards if card["ordered"] is not None]
    lifts = [c["ordered"][0] - max(Q(0), c["uncoupled"][0]) for c in new]
    return {"admitted": len(cards), "nonadmitted": len(rows) - len(cards), "statuses": Counter(c["status"] for c in cards),
            "uncoupled_bounded": len(old), "uncoupled_covered": sum(a <= truth <= b for a, b in old),
            "uncoupled_width_sum_mm2": sum(b - a for a, b in old), "total_nonnegative_bounded": sum(b >= 0 for _, b in old),
            "total_nonnegative_covered": sum(max(Q(0), a) <= truth <= b for a, b in old),
            "ordered_covered": sum(c["ordered"][0] <= truth <= c["ordered"][1] for c in new),
            "ordered_width_sum_mm2": sum(c["ordered"][1] - c["ordered"][0] for c in new),
            "ordered_positive_lower": sum(c["ordered"][0] > 0 for c in new),
            "matched_total_positive_lower": sum(c["uncoupled"][0] > 0 for c in new),
            "strict_lower_lifts": sum(x > 0 for x in lifts), "lower_lift_sum_mm2": sum(lifts),
            "stationary_lowers": sum(x["stationary_cell_lower"] for x in new),
            "limiting_lower_shifts": sum(not x["lower_shift_admitted"] for x in new),
            "limiting_upper_shifts": sum(not x["upper_shift_admitted"] for x in new),
            "strictly_smaller_upper": sum(x["ordered"][1] < x["uncoupled"][1] for x in new)}


def verify_group(saved, labels, before, after, sites, width, fit, noise, radius, design, truth, stats):
    from area import area_interval

    shifts = sorted({radius * Q(w) for w in design["shifts_per_radius"]})
    drift = radius * Q(design["drift_cap_per_radius"])
    rows = []
    matches, pos = 0, [0, 0, 0]
    lift = Q(0)
    for pattern, x, y in product(("zero", "alternating"), shifts, shifts):
        error = [Q(0)] * len(sites) if pattern == "zero" else [noise if i % 2 == 0 else -noise for i in range(len(sites))]
        first = tuple(before.at(a + x) + e for a, e in zip(sites, error, strict=True))
        last = tuple(after.at(a + y) - e for a, e in zip(sites, error, strict=True))
        caps = {"independent": 2 * radius}
        if abs(x - y) <= drift:
            caps["bounded_drift"] = drift
        if x == y:
            caps["shared"] = Q(0)
        independent = optimize(sites, first, last, width, fit, noise, radius, caps, area_interval,
                               integrate=interpolate, domain=excluded_intervals)
        stats["witnesses"] += verify_witnesses(independent, sites, first, last, width, fit, noise, caps, radius)
        actual = certificate(tuple(t + x for t in sites), first, tuple(t + y for t in sites), last, width, fit, noise)
        if actual["ordered"] is not None:
            for card in independent.values():
                lo, hi = card["ordered"]
                need(lo <= actual["ordered"][0] <= actual["ordered"][1] <= hi, "injected placement lies inside fitted hull")
        if x == y == 0 and pattern == "zero":
            need(json.loads(encode(independent)) == saved["nominal"], "independent nominal translation bounds")
            for u, v in product(shifts, shifts):
                point = certificate(tuple(t + u for t in sites), first, tuple(t + v for t in sites),
                                    last, width, fit, noise)
                if point["ordered"] is not None:
                    for key, cap in caps.items():
                        if abs(v - u) <= cap:
                            a, b = independent[key]["ordered"]
                            need(a <= point["ordered"][0] <= point["ordered"][1] <= b, "interior sampled shifts verified")
                    stats["sampled_shifts"] += 1
        if "shared" in caps and independent["shared"]["ordered"] is not None:
            matches += 1
            a, b, c = [independent[k]["ordered"][0] for k in labels]
            for j, z in enumerate((a, b, c)):
                pos[j] += z > 0
            lift += c - a
        rows.append({"pattern": pattern, "shift_mm": (x, y), "intervals_mm2": independent})
    stats["cases"] += len(rows)
    need(saved["scenarios"] == len(rows) and sha256(encode(rows)).hexdigest() == saved["scenarios_sha256"],
         "every relative-shift scenario reproduced")
    need(json.loads(encode({"matched": matches, "independent_positive": pos[0], "bounded_drift_positive": pos[1],
         "shared_positive": pos[2], "shared_minus_independent_lower_sum_mm2": lift})) == saved["equal_shift_match"],
         "independent matched positivity and lower-loss calculation")
    for tag in labels:
        need(json.loads(encode(group_totals(rows, truth, tag))) == saved["arms"][tag], "independent scenario totals")


def check_primary(report, arms, radius):
    chosen = [r["radii_mm"][radius] for r in report["folds"]["40_to_50_Nm"]["adjacent"]]
    checks = {}
    for key in arms:
        rows = [r["arms"][key] for r in chosen]
        fields = report["primary"]["arms"][key]
        raw = {k: sum(r[k] for r in rows) for k in fields if k != "mean_lower_lift_mm2"}
        raw["mean_lower_lift_mm2"] = sum(Q(r["lower_lift_sum_mm2"]) for r in rows) / sum(r["statuses"].get("bounded", 0) for r in rows)
        checks[key] = raw
    matched = {k: sum((Q(r["equal_shift_match"][k]) if "mm2" in k else r["equal_shift_match"][k]) for r in chosen)
               for k in chosen[0]["equal_shift_match"]}
    need(json.loads(encode({"radius_mm": radius, "arms": checks, "equal_shift_match": matched,
        "criterion_met": all(a["admitted"] == a["ordered_covered"] > 0 and a["mean_lower_lift_mm2"] > 0 for a in checks.values())}))
        == report["primary"], "independent primary outcome")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    frozen(plan, args.freeze_sha256)
    (design, ((api, (protocol, benchmark, _), area), _), _), previous = bind(plan)
    width, noise = Q(design["span_mm"]), Q(design["axial_error_mm"])
    frames, count = api.read_archive(protocol, benchmark, width)
    path = HERE / "results/study.json"
    result = read(path)
    need(read(HERE / "results/first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256} and
         (result["version"], result["freeze_sha256"], result["source_rows"]) ==
         (plan["version"], args.freeze_sha256, count), "same bound study and attempt")
    stats = {"cases": 0, "witnesses": 0, "sampled_shifts": 0}
    for key, fold in area["folds"].items():
        layout = fold["designs"]["area_fit_center_sites"]
        sites, fit = (tuple(map(Q, layout[k])) for k in ("sites_mm", "fit_rise_fall_diameter"))
        ids = [tuple(r["target"]) for r in layout["by_axial_error"][design["axial_error_mm"]]["cases"]]
        current, old = result["folds"][key], previous["folds"][key]
        for (a, b), row, inherited in zip([*pairwise(ids), (ids[0], ids[-1])],
                [*current["adjacent"], current["first_to_last"]], [*old["adjacent"], old["first_to_last"]], strict=True):
            truth = frames[b][1] - frames[a][1]
            need(row["earlier"] == inherited["earlier"] == list(a) and row["later"] == inherited["later"] == list(b) and
                 row["front_members"] == inherited["front_members"] and Q(row["true_change_mm2"]) == truth,
                 "same pairs and source area change")
            for label in design["radii_mm"]:
                verify_group(row["radii_mm"][label], plan["arms"], frames[a][0], frames[b][0], sites,
                             width, fit, noise, Q(label), design, truth, stats)
    check_primary(result, plan["arms"], design["primary_radius_mm"])
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), **stats}))


if __name__ == "__main__":
    main()
