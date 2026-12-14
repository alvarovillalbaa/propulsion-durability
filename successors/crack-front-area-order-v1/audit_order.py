"""Independently integrate pointwise gap envelopes and audit every injection."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, pairwise, product
import json

from run_order import HERE, bind, digest, encode, frozen, need, read


def integral(first, early, last, late, width, slope, diameter, noise, ramp=None):
    """Integrate the signed and positive gap by endpoint interpolation."""
    groups = ((first, tuple(-y for y in early)), (last, late))
    ends = {Q(0), width, *first, *last}
    if ramp is not None:
        ends.update(q for x in (*first, *last) for q in (x - ramp, x + ramp) if 0 < q < width)

    def entries(q, group):
        points, height = group
        return [h - noise - slope * abs(q - x) - (
            diameter if ramp is None else diameter * min(Q(1), abs(q - x) / ramp))
                for x, h in zip(points, height, strict=True)]

    raw = positive = Q(0)
    for a, b in pairwise(sorted(ends)):
        families = [list(zip(entries(a, family), entries(b, family), strict=True)) for family in groups]
        cuts = {Q(0), Q(1)}
        for family in families:
            for (p, q), (r, s) in combinations(family, 2):
                if (p - r) * (q - s) < 0:
                    cuts.add((p - r) / (p - r + s - q))

        def gap(p):
            return sum(max((1 - p) * x + p * y for x, y in lines) for lines in families)

        for u, v in pairwise(sorted(cuts)):
            at_u, at_v = gap(u), gap(v)
            dx = (v - u) * (b - a)
            signed = dx * (at_u + at_v) / 2
            raw += signed
            if min(at_u, at_v) >= 0:
                positive += signed
            elif max(at_u, at_v) > 0:
                positive += dx * max(at_u, at_v) ** 2 / (2 * abs(at_u - at_v))
    return raw, positive


def certificate(first, early, last, late, width, fit, noise, ramp=None):
    p, m, d = fit
    slope, tilt = (p + m) / 2, (p - m) / 2
    old, new = ([v - tilt * x for v, x in zip(h, sites, strict=True)]
                for h, sites in ((early, first), (late, last)))

    def lower(x, u, v):
        return max(value - noise - slope * abs(y - x) - (
            (d if y != x else Q(0)) if ramp is None else d * min(Q(1), abs(y - x) / ramp))
                   for y, value in zip(u, v, strict=True))

    for axis, value in ((first, old), (last, new)):
        if any(lower(q, axis, value) > v + noise for q, v in zip(axis, value, strict=True)):
            return {"status": "individual_conflict", "uncoupled": None, "ordered": None}
    lo, positive = integral(first, old, last, new, width, slope, d, noise, ramp)
    hi = -integral(last, new, first, old, width, slope, d, noise, ramp)[0]
    ordered = all(lower(q, first, old) <= v + noise for q, v in zip(last, new, strict=True))
    return {"status": "bounded" if ordered else "pointwise_conflict",
            "uncoupled": (lo, hi), "ordered": (positive, hi) if ordered else None}


def independent_summary(rows, truth, arm):
    statuses = Counter()
    stats = dict.fromkeys(("admitted", "nonadmitted", "uncoupled_bounded", "uncoupled_covered",
         "uncoupled_width_sum_mm2", "total_nonnegative_bounded", "total_nonnegative_covered", "ordered_covered",
         "ordered_width_sum_mm2", "ordered_positive_lower", "matched_total_positive_lower",
         "strict_lower_lifts", "lower_lift_sum_mm2"), 0)
    for row in rows:
        if arm not in row["intervals_mm2"]:
            stats["nonadmitted"] += 1
            continue
        card = row["intervals_mm2"][arm]
        stats["admitted"] += 1
        statuses[card["status"]] += 1
        if card["uncoupled"] is None:
            continue
        a, b = card["uncoupled"]
        stats["uncoupled_bounded"] += 1
        stats["uncoupled_covered"] += a <= truth <= b
        stats["uncoupled_width_sum_mm2"] += b - a
        stats["total_nonnegative_bounded"] += b >= 0
        stats["total_nonnegative_covered"] += max(Q(0), a) <= truth <= b
        if card["ordered"] is not None:
            c, d = card["ordered"]
            need(max(Q(0), a) <= c <= d == b, "ordered interval subset of total constraint")
            stats["ordered_width_sum_mm2"] += d - c
            stats["ordered_covered"] += c <= truth <= d
            stats["ordered_positive_lower"] += c > 0
            stats["matched_total_positive_lower"] += a > 0
            stats["strict_lower_lifts"] += c > max(Q(0), a)
            stats["lower_lift_sum_mm2"] += c - max(Q(0), a)
    return stats | {"statuses": statuses}


def verify_group(saved, arms, before, after, sites, width, fit, noise, shifts, radius, truth, stats):
    def at_delta(first, early, last, late, ramp=None):
        return certificate(first, early, last, late, width, fit, noise, ramp)

    translated = {x: tuple(p + x for p in sites) for x in shifts}
    points = tuple(x for x in shifts if abs(x) == radius)
    rows = []
    for style, a, b in product(("zero", "alternating"), shifts, shifts):
        errors = [Q(0)] * len(sites) if style == "zero" else [noise if i % 2 == 0 else -noise for i in range(len(sites))]
        early = tuple(before.at(p) + e for p, e in zip(translated[a], errors, strict=True))
        late = tuple(after.at(p) - e for p, e in zip(translated[b], errors, strict=True))
        records = {"known_positions": at_delta(translated[a], early, translated[b], late)}
        if a == b:
            edges = [at_delta(translated[x], early, translated[x], late) for x in points]
            status = {r["status"] for r in edges}
            need(len(status) == 1, "shared feasibility independent of movement")
            merged = {"status": status.pop()}
            for key in ("uncoupled", "ordered"):
                vals = [r[key] for r in edges]
                merged[key] = (min(v[0] for v in vals), max(v[1] for v in vals)) if vals[0] is not None else None
            records["shared"] = merged
            if merged["ordered"] is not None and radius:
                for delta in (-radius / 2, Q(0), radius / 2):
                    coords = tuple(x + delta for x in sites)
                    inside = at_delta(coords, early, coords, late)["ordered"]
                    need(inside is not None and merged["ordered"][0] <= inside[0] <= inside[1] <= merged["ordered"][1],
                         "interior shared samples inside endpoint hull")
                    stats["interior_checks"] += 1
        if style == "zero" and a == b == 0:
            need(json.loads(encode(records)) == saved["nominal"], "independent nominal endpoints")
            direct = records["known_positions"]["ordered"]
            if direct is not None:
                ramp = min(Q(1, 1000), *(b - a for a, b in pairwise(sites)))
                smooth = at_delta(sites, early, sites, late, ramp)["ordered"]
                tolerance = 4 * len(sites) * fit[2] * ramp
                need(smooth is not None and 0 <= smooth[0] - direct[0] <= tolerance and
                     0 <= direct[1] - smooth[1] <= tolerance, "continuous witness approximation inside shrinking error")
                stats["continuous_controls"] += 1
        rows.append({"pattern": style, "shift_mm": (a, b), "intervals_mm2": records})
    need(saved["scenarios"] == len(rows) and sha256(encode(rows)).hexdigest() == saved["scenarios_sha256"],
         "all exact shifted scenario records reproduced")
    for name in arms:
        need(json.loads(encode(independent_summary(rows, truth, name))) == saved["arms"][name], "all grouped counts reproduced")
    stats["cases"] += len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    frozen(plan, args.freeze_sha256)
    source = bind(plan)
    design, ((api, (protocol, benchmark, _), old), pairing), placement = source
    width, noise = Q(design["span_mm"]), Q(design["axial_error_mm"])
    frames, source_rows = api.read_archive(protocol, benchmark, width)
    path = HERE / "results/study.json"
    report = read(path)
    need(read(HERE / "results/first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256} and
         (report["version"], report["freeze_sha256"], report["source_rows"]) ==
         (plan["version"], args.freeze_sha256, source_rows), "same freeze, source roster and attempt")
    stats = {"cases": 0, "continuous_controls": 0, "interior_checks": 0, "archived_order_checks": 0}
    for key, fold in old["folds"].items():
        layout = fold["designs"]["area_fit_center_sites"]
        sites, fit = (tuple(map(Q, layout[x])) for x in ("sites_mm", "fit_rise_fall_diameter"))
        ids = [tuple(r["target"]) for r in layout["by_axial_error"][design["axial_error_mm"]]["cases"]]
        submitted, cited = report["folds"][key], pairing["folds"][key]
        ip = placement["folds"][key]
        for (a, b), row, previous, shapes in zip([*pairwise(ids), (ids[0], ids[-1])],
                [*submitted["adjacent"], submitted["first_to_last"]], [*ip["adjacent"], ip["first_to_last"]],
                [*cited["adjacent"], cited["first_to_last"]], strict=True):
            before, after = frames[a][0], frames[b][0]
            truth = frames[b][1] - frames[a][1]
            support = set(before.positions) | set(after.positions)
            order = min(after.at(q) - before.at(q) for q in support)
            need(order == Q(row["source_minimum_advance_mm"]) > 0 and row["earlier"] == list(a) and row["later"] == list(b) and
                 row["front_members"] == shapes["front_members"] and Q(row["true_change_mm2"]) == truth,
                 "matched ordered archived profiles")
            stats["archived_order_checks"] += 1
            for label in design["radii_mm"]:
                r = Q(label)
                shifts = sorted({r * Q(t) for t in design["shifts_per_radius"]})
                verify_group(row["radii_mm"][label], plan["arms"], before, after, sites, width, fit, noise, shifts, r, truth, stats)
                for arm in plan["arms"]:
                    want = previous["radii_mm"][label]["summary"][arm]
                    actual = row["radii_mm"][label]["arms"][arm]
                    need((want["bounded"], want["covered"], want["width_sum_mm2"]) ==
                         (actual["uncoupled_bounded"], actual["uncoupled_covered"], actual["uncoupled_width_sum_mm2"]),
                         "previous unconstrained group checks")
    chosen = design["primary_radius_mm"]
    rollup = {}
    for arm in plan["arms"]:
        cards = [row["radii_mm"][chosen]["arms"][arm] for row in report["folds"]["40_to_50_Nm"]["adjacent"]]
        totals = lambda key: sum(card[key] for card in cards)
        eligible = sum(c["statuses"].get("bounded", 0) for c in cards)
        rollup[arm] = {"admitted": totals("admitted"), "bounded": eligible, "covered": totals("ordered_covered"),
                       "mean_lower_lift_mm2": sum(Q(c["lower_lift_sum_mm2"]) for c in cards) / eligible if eligible else None,
                       "strict_lower_lifts": totals("strict_lower_lifts"), "positive_total_only": totals("matched_total_positive_lower"),
                       "positive_pointwise_order": totals("ordered_positive_lower")}
    met = all(r["admitted"] == r["covered"] > 0 for r in rollup.values()) and rollup["shared"]["mean_lower_lift_mm2"] > 0
    need(json.loads(encode({"radius_mm": chosen, "arms": rollup, "criterion_met": met})) == report["primary"],
         "independent primary disposition")
    need(stats["archived_order_checks"] == 16, "complete pair roster")
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), "source_rows": source_rows, **stats}))


if __name__ == "__main__":
    main()
