"""Verify exact layouts by gap chains and reconstruct archived interval scores."""

from bisect import bisect_right
from fractions import Fraction as Q
from itertools import combinations, pairwise, product
import json

from run import HERE, archive, bind, digest, fold_input, load, require


def chain_bound(width, spacing, count, missing, rise, fall):
    step = missing + 1
    interior = count - 2 * step + 1
    jumps = (interior + step - 1) // step
    shift = jumps * step - interior
    require(interior >= 0 and 0 <= shift < step, "covered edge-index gap")
    return (width + shift * spacing) / ((jumps + 1) * (1 / rise + 1 / fall))


def distance(x, y, rise, fall):
    return rise * (y - x) if x <= y else fall * (x - y)


def band(observations, width, fit):
    rise, fall, diameter, axial = fit
    violation = max(b - a - distance(x, y, rise, fall)
                    for (x, a), (y, b) in product(observations, repeat=2))
    if violation > diameter + 2 * axial:
        return None
    critical = {Q(0), width, *(x for x, _ in observations)}
    for (x, a), (y, b) in combinations(observations, 2):
        meeting = (b - a + fall * y + rise * x) / (rise + fall)
        if x <= meeting <= y:
            critical.add(meeting)
    ceiling = max(min(a + distance(x, y, rise, fall) for x, a in observations) for y in critical)
    return max(a for _, a in observations) - axial, ceiling + diameter + axial, violation <= diameter


def at(front, site):
    i = min(bisect_right(front.positions, site) - 1, len(front.positions) - 2)
    x, y = front.positions[i:i + 2]
    a, b = front.extension[i:i + 2]
    return ((y - site) * a + (site - x) * b) / (y - x)


def inspect(record, missing, width, spacing, fit, parent_rows, fronts):
    sites = list(map(Q, record["sites_mm"]))
    require(0 <= sites[0] <= sites[-1] <= width and all(y - x >= spacing for x, y in pairwise(sites)), "installed site constraints")
    kept = list(combinations(range(len(sites)), len(sites) - missing))
    flat_widths = []
    for pattern in kept:
        zero = band([(sites[i], Q(0)) for i in pattern], width, fit)
        flat_widths.append(zero[1] - zero[0])
    worst = max(flat_widths)
    require(record["patterns"] == len(kept) and record["worst_loss_patterns"] == flat_widths.count(worst)
            and Q(record["sharp_width_mm"]) == worst and Q(record["radius_mm"]) == worst - fit[2] - 2 * fit[3],
            "attained flat-reading minimax widths and omission counts")
    for row, previous in zip(record["frames"], parent_rows, strict=True):
        require(row["target"] == previous["target"] and row["whole_front_compatible"] == previous["whole_front_compatible"],
                "unaltered target and front membership")
        front = fronts[tuple(row["target"])][0]
        expected = [(s, at(front, s)) for s in sites]
        require(list(map(Q, row["readings_mm"])) == [v for _, v in expected] and Q(row["peak_mm"]) == max(front.extension),
                "exact archived readings and peak")
        peak = Q(row["peak_mm"])
        axial = fit[3]
        widths, consistent, include = [], 0, 0
        for pattern in kept:
            answer = band([expected[i] for i in pattern], width, fit)
            if answer is None:
                continue
            lo, hi, valid = answer
            consistent += valid
            include += valid and lo + axial <= peak <= hi - axial
            widths.append(hi - lo)
        require((row["nominal_bounded"], row["all_errors_consistent"], row["all_errors_include_peak"], row["widest_nominal_mm"])
                == (len(widths), consistent, include, str(max(widths)) if widths else None), "complete archive score parity")
    return len(kept) * len(parent_rows), len(kept)


def main():
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    result = load(HERE / "results/study.json")
    require(result["freeze_sha256"] == digest(HERE / "freeze.json"), "study freeze")
    width, spacing, axial = [Q(plan[k]) for k in ("span_mm", "minimum_transverse_spacing_mm", "axial_error_mm")]
    fronts, source_rows = archive(bound, width)
    radius_checks = frame_roles = flat_patterns = 0
    primary_checks = []
    for name, parent in bound[2]["folds"].items():
        fit, saved = fold_input(parent, axial)
        row = result["folds"][name]
        old = row["intact_reference"]
        roles, flats = inspect(old, 0, width, spacing, fit, saved["cases"], fronts)
        require(Q(old["sharp_width_mm"]) == Q(saved["sharp_width_mm"]), "same intact comparator")
        frame_roles += roles
        flat_patterns += flats
        for loss, counts in plan["design_grid"].items():
            branch = row["by_missing_count"][loss]
            missing = int(loss)
            require(counts == list(range(counts[0], counts[-1] + 1)) and counts[0] - 1 - missing < 3,
                    "smaller omitted counts cannot retain three readings")
            qualifying = []
            for n, design in zip(counts, branch["designs"], strict=True):
                require(design["count"] == n, "complete installed design grid")
                for label in ("optimal", "intact_spacing_control"):
                    arm = design[label]
                    require(len(arm["sites_mm"]) == n, "installed count verified")
                    roles, flats = inspect(arm, missing, width, spacing, fit, saved["cases"], fronts)
                    frame_roles += roles
                    flat_patterns += flats
                optimized = design["optimal"]
                radius = Q(optimized["radius_mm"])
                require(chain_bound(width, spacing, n, missing, *fit[:2]) == radius,
                        "independent edge-gap chain gives same optimum")
                cycle = design["tight_cycle"]
                require(sum(Q(b) + Q(c) * radius for _, _, b, c in cycle) == 0
                        and sum(Q(c) for _, _, _, c in cycle) > 0
                        and all(cur[1] == nxt[0] for cur, nxt in zip(cycle, cycle[1:] + cycle[:1], strict=True)),
                        "infeasibility certificate tight at optimum")
                radius_checks += 1
                if Q(optimized["sharp_width_mm"]) <= Q(old["sharp_width_mm"]):
                    qualifying.append((n, optimized))
            require(min((n for n, _ in qualifying), default=None) == branch["first_qualifying_count"], "minimum installed count")
            if name == "40_to_50_Nm":
                primary_checks.append(bool(qualifying) and len(qualifying[0][1]["frames"]) == 8 and all(
                    x["all_errors_include_peak"] == qualifying[0][1]["patterns"] for x in qualifying[0][1]["frames"]))
    require(result["primary_criterion_met"] == all(primary_checks) and frame_roles == result["archived_frame_loss_roles"]
            and source_rows == result["archive_source_rows"], "complete scored cohort and decision")
    print(json.dumps({"status": "PASS", "exact_radius_lower_bounds": radius_checks, "flat_loss_patterns": flat_patterns,
                      "independent_frame_loss_roles": frame_roles}))


if __name__ == "__main__":
    main()
