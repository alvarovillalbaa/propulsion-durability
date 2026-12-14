"""Check literal secants and invert the donor envelope via pair inequalities."""

import argparse
from decimal import Decimal as D
from fractions import Fraction as Q
from itertools import pairwise, product

from run_bridge import admit, bind, encode, need, recorded


def value_at(rows, point):
    for (xs, ys), (xt, yt) in pairwise(rows):
        if ys <= point <= yt:
            return ((yt - point) * xs + (point - ys) * xt) / (yt - ys)
    raise ValueError("location outside the published profile")


def audit_coupon_near(earlier, names, registers, queries, half, minimum):
    points = 0
    rates = {k: [] for k in queries}
    columns = (D(1) - D(earlier["poisson_ratio"])**2) * 1000
    for n, path in names.items():
        samples = []
        with path.open(encoding="ascii") as file:
            next(file)
            for line in file:
                _, _, rate, driving, _ = line.split(";")
                samples.append((Q(D(driving) * columns), Q(rate)))
        points += len(samples)
        values = [g for g, _ in samples]
        lo, hi = min(values), max(values)
        for k, q in queries.items():
            available = sorted(v for g, v in samples if abs(g - q) <= half)
            m = len(available)
            middle = (available[m // 2] + available[(m - 1) // 2]) / 2 if m else None
            recorded = registers[k]["coupons"][n]
            saved = recorded["median_rate_mm_per_cycle"]
            actual = Q(saved) if saved is not None else None
            ok = lo <= q <= hi and m >= minimum and middle > 0
            need(list(map(Q, recorded["energy_support_J_m2"])) == [lo, hi]
                 and recorded["rows_in_window"] == m and recorded["eligible"] == ok and actual == middle,
                 "literal local coupon rates and bracket")
            if ok:
                rates[k].append(middle)
    answer = {}
    for k, records in registers.items():
        possible = [min(rates[k]), max(rates[k])] if len(rates[k]) == len(names) else None
        observed = records["rate_range_mm_per_cycle"]
        need(Q(records["query_J_m2"]) == queries[k] and
             (list(map(Q, observed)) if observed is not None else None) == possible, "verified driving-force availability")
        answer[k] = possible
    return points, answer


def intersect_conditions(lines):
    lo, hi = Q(0), Q(1)
    for a, b in lines:
        # The affine inequality is a + (b-a)*t >= 0.
        if a < 0 and b < 0:
            return None
        if a < 0:
            lo = max(lo, -a / (b - a))
        if b < 0:
            hi = min(hi, a / (a - b))
    return (lo, hi) if lo <= hi else None


def independent_inverse(value, curves, grid, spacing):
    if value <= 0:
        return []
    intervals = [(p, p) for p in grid if
                 any(f[p] >= value for f in curves) and any(f[p] <= value for f in curves)]
    for p, q in pairwise(grid):
        if q - p != spacing:
            continue
        for above, below in product(curves, repeat=2):
            pair = intersect_conditions(((above[p] - value, above[q] - value),
                                         (value - below[p], value - below[q])))
            if pair is not None:
                a, b = pair
                intervals.append((p * (1 - a) + q * a, p * (1 - b) + q * b))
    coverage = []
    for a, b in sorted(intervals):
        if not coverage or a > coverage[-1][1]:
            coverage.append([a, b])
        elif b > coverage[-1][1]:
            coverage[-1][1] = b
    return coverage


def audit(plan, earlier, ancestor, names, selected, study, pin):
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin
         and set(study["specimens"]) == set(selected), "same frozen experiments")
    moment = Q(plan["nominal_moment_Nm"]) * 1000
    b, h = Q(plan["plate_width_mm"]), Q(plan["arm_thickness_mm"])
    nu, modulus = Q(plan["symmetric_poisson_sensitivity"]), Q(plan["flexural_modulus_MPa"])
    eq2 = 12 * (moment / b)**2 / h**3 / modulus * (1 + nu) * (1 - nu) * 1000
    raw_rows, rates = audit_coupon_near(earlier, names, study["driving_force_references"],
                                       {"reported": Q(plan["reported_unreinforced_G_J_m2"]), "equation_2_symmetric_product": eq2},
                                       Q(plan["coupon_halfwidth_J_m2"]), plan["minimum_near_drive_rows_per_coupon"])
    geo = 0
    edge = plan["reinforcement_front_extension_mm"]
    left, right = map(Q, plan["reinforcement_transverse_strip_mm"])
    mid = Q(plan["center_transverse_mm"])
    spacing = Q(earlier["energy_bin_width_J_m2"])
    curve_group = [{Q(earlier["energy_min_J_m2"]) + spacing * (i + Q(1, 2)):
                    Q(ancestor["coupons"][n]["bins"][i]["median_rate_mm_per_cycle"])
                    for i in ancestor["cohort_bins"]} for n in names]
    supported = [t for t in curve_group[0] if min(f[t] for f in curve_group) > 0]
    need(list(map(Q, study["inverse_supported_bin_centers_J_m2"])) == supported,
         "inverse restricted to shared positive energy bins")
    checks, attempted = 0, 0
    for specimen, files in selected.items():
        panel = study["specimens"][specimen]
        features = {}
        for cycle, path in files.items():
            coords = [tuple(map(Q, s.split(","))) for s in path.read_text(encoding="ascii").splitlines()]
            local = [x for x, y in coords if left <= y <= right]
            maximum = max([*local, value_at(coords, left), value_at(coords, right)])
            center = value_at(coords, mid)
            f = panel["fronts"][str(cycle)]
            need(f["source_rows"] == len(coords) and Q(f["center_mm"]) == center
                 and Q(f["strip_max_mm"]) == maximum, "literal recorded center and reinforcement-strip maximum")
            features[cycle] = center, maximum
            geo += len(coords)
        for (p, q), case in zip(pairwise(files), panel["intervals"], strict=True):
            gp, gq = features[p], features[q]
            count = q - p
            change = gq[0] - gp[0]
            rate = change / count
            before = gp[1] < edge and gq[1] < edge
            need(case["cycles"] == [p, q] and case["elapsed_cycles"] == count
                 and Q(case["center_growth_mm"]) == change and Q(case["center_secant_mm_per_cycle"]) == rate
                 and case["both_observed_strips_before_edge"] is before, "exact geometric support and secant")
            for name, band in rates.items():
                result = case["constant_drive_comparisons"][name]
                if before and band is not None:
                    a, b = (s * count for s in band)
                    need(list(map(Q, result["coupon_growth_mm"])) == [a, b] and
                         Q(result["minimum_endpoint_halfwidth_mm"]) == abs(min(max(change, a), b) - change) / 2,
                         "exact endpoint uncertainty threshold")
                    attempted += 1
                else:
                    need(result is None, "unsupported transfer retained")
            inverse = [list(map(Q, r)) for r in case["equivalent_drive_J_m2"]]
            need(inverse == independent_inverse(rate, curve_group, supported, spacing),
                 "literal inverse envelope over supported intervals")
            checks += 1
    return {"status": "PASS", "coupon_rows_checked": raw_rows, "front_rows_checked": geo,
            "intervals_with_constant_drive_comparison": attempted, "inverse_secants_checked": checks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *bound, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    report = audit(*bound, study, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
