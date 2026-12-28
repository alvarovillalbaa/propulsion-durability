"""Check both witness fronts and enumerate every candidate fault independently."""

from bisect import bisect_right
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, pairwise
import json

from run import HERE, bind, case_groups, digest, encode, load, metrics, registered, require


def subdivisions(explanations):
    remaining = sorted(explanations)
    components = []
    while remaining:
        left, right = remaining.pop(0)
        while remaining and remaining[0][0] <= right:
            _, other = remaining.pop(0)
            right = max(right, other)
        components.append([left, right])
    return components


def audit_cases(plan, values, sites, width, fit, evaluate):
    def evaluate_case(pattern, values, faulty_index, delta):
        report = [(x, v + delta if i == faulty_index else v) for i, (x, v) in enumerate(zip(sites, values, strict=True))]
        candidates = {}
        for i in range(len(sites)):
            x, y = zip(*(report[:i] + report[i + 1:]), strict=True)
            band = evaluate(y, x, width, *fit)
            if band is not None:
                candidates[i] = band
        x, y = zip(*report, strict=True)
        full = evaluate(y, x, width, *fit)
        return {"pattern": pattern, "bad_index": faulty_index, "offset_mm": delta, "viable_omissions": list(candidates),
                "union_mm": subdivisions(candidates.values()), "all_trusted_mm": full,
                "known_position_mm": full if faulty_index is None else candidates.get(faulty_index)}

    outcomes = []
    for pattern in plan["honest_error_patterns"]:
        base = values if pattern == "zero" else [v + fit[-1] * (-1)**i for i, v in enumerate(values)]
        outcomes.append(evaluate_case(pattern, base, None, Q(0)))
        for i in range(len(sites)):
            outcomes.extend(evaluate_case(pattern, base, i, Q(change)) for change in plan["injected_axial_offsets_mm"])
    return outcomes


def audit_witness(record, sites, width, fit, evaluate):
    rise, fall, diameter, axial = fit
    nodes = [tuple(map(Q, row)) for row in record["high_front_knots_mm"]]
    require(nodes[0][0] == 0 and nodes[-1][0] == width and all(abs(high - trend) <= diameter / 2 for _, trend, high in nodes),
            "witness spans the physical region and stays within tube")
    for (x, u, _), (y, v, _) in pairwise(nodes):
        require(x < y and -fall * (y - x) <= v - u <= rise * (y - x), "independent high-trend derivative inequalities")
    a, b = record["shared_pair_omitted"]
    require(0 <= a < b < len(sites), "two different candidate fault sites")
    readings = list(map(Q, record["readings_mm"]))
    high_at = {x: value for x, _, value in nodes}
    high_peak = high_at[Q(record["high_peak_position_mm"])]
    low = Q(record["low_constant_front_mm"])
    require(high_peak == max(high_at.values()) and
            all(abs(v - low) <= axial for i, v in enumerate(readings) if i != b) and
            all(abs(v - high_at[sites[i]]) <= axial for i, v in enumerate(readings) if i != a),
            "both raw fronts can produce the same one-fault report")
    best = Q(0)
    for first, second in combinations(range(len(sites)), 2):
        shared = [x for i, x in enumerate(sites) if i not in (first, second)]
        interval = evaluate([Q(0)] * len(shared), shared, width, *fit)
        require(interval is not None, "flat reports have a solution")
        best = max(best, interval[1] - interval[0])
    require(best == high_peak - low == Q(record["sharp_hull_width_mm"])
            and best - 2 * axial - diameter == Q(record["geometric_radius_mm"]), "attained dissimilar explanations and exhaustive two-erasure bound")
    return best


def at(front, x):
    slot = min(len(front.positions) - 2, bisect_right(front.positions, x) - 1)
    a, b = front.positions[slot:slot + 2]
    v, w = front.extension[slot:slot + 2]
    return ((b - x) * v + (x - a) * w) / (b - a)


def main():
    plan = load(HERE / "protocol.json")
    parent, design, directional, accepted = bind(plan)
    from check_directional import independent_band

    report = load(HERE / "results/study.json")
    require(report["freeze_sha256"] == digest(HERE / "freeze.json"), "same frozen plan and capture")
    width, axial, separation = [Q(design[k]) for k in ("span_mm", "axial_error_mm", "minimum_transverse_spacing_mm")]
    fronts, rows = parent.archive(directional, width)
    require(rows == report["source_rows"], "same observed source rows")
    checks = groups = witnesses = 0
    for key, frozen in directional[2]["folds"].items():
        fit, saved = parent.fold_input(frozen, axial)
        fold = report["folds"][key]
        target = Q(saved["sharp_width_mm"])
        require(Q(fold["intact_three_width_mm"]) == target, "frozen intact comparator")
        minimum = fold["minimum_installed_for_intact_width"]
        for count in range(5, minimum):
            # A chain of three-index skip gaps bounds displacement across the two earliest/latest survivors.
            distance = count - 5
            jumps = (distance + 2) // 3
            extra = jumps * 3 - distance
            lower = (width + extra * separation) / ((1 / fit[0] + 1 / fit[1]) * (jumps + 1))
            require(lower + fit[2] + 2 * axial > target, "independent known-two-erasure minimum-count exclusion")
        for spec in plan["tested_layouts"]:
            outcome = fold["layouts"][spec["name"]]
            sites = list(map(Q, outcome["sites_mm"]))
            inherited = registered(accepted["folds"][key], spec)
            require(sites == list(map(Q, inherited["sites_mm"])) and all(y - x >= separation for x, y in pairwise(sites)),
                    "fixed registered positions and spacing")
            sharp = audit_witness(outcome["witness"], sites, width, fit, independent_band)
            if spec["name"] == "unknown_fault_11":
                require(len(sites) == minimum and sharp <= target, "constructive minimum count")
            witnesses += 1
            pooled = []
            for original, row in zip(saved["cases"], outcome["profiles"], strict=True):
                frame = fronts[tuple(original["target"])][0]
                trials = audit_cases(plan, [at(frame, x) for x in sites], sites, width, fit, independent_band)
                require(sha256(encode(trials)).hexdigest() == row["cases_sha256"], "exhaustive grouping and union tape")
                items = [(max(frame.extension), case) for case in trials]
                require(row["target"] == original["target"] and row["whole_front_compatible"] == original["whole_front_compatible"]
                        and encode(metrics(items)) == encode(row["summary"]), "every source frame and its score summary")
                pooled.extend(items)
                checks += len(trials)
            require(encode(case_groups(pooled)) == encode(outcome["groups"]), "complete perturbation summaries")
            groups += 1
    high = report["folds"]["40_to_50_Nm"]["layouts"]["unknown_fault_11"]
    n = high["groups"]["injected"]
    require(report["primary_criterion_met"] == (len(high["profiles"]) == 8 and n["roles"] == n["union_covers"]), "exact primary decision")
    print(json.dumps({"status": "PASS", "independent_full_fault_roles": checks, "layout_groups": groups, "attained_witnesses": witnesses}))


if __name__ == "__main__":
    main()
