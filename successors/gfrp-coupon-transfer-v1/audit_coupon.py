"""Verify raw records, held-out predictions and weighted normal equations."""

import argparse
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q

from run_coupon import admit, bind, encode, need, recorded

TOLERANCE = D("1e-38")


def close(a, b):
    return abs(D(a) - D(b)) <= TOLERANCE


def midpoint(items):
    values = sorted(items)
    count = len(values)
    return (values[(count - 1) // 2] + values[count // 2]) / 2


def audit_input(path, saved, plan):
    factor = (1 - Q(plan["poisson_ratio"]) ** 2) * 1000
    lo, hi, width = (plan[k] for k in ("energy_min_J_m2", "energy_max_J_m2", "energy_bin_width_J_m2"))
    lists = [[] for _ in range((hi - lo) // width)]
    rows = zeros = 0
    end = D(0)
    with path.open(encoding="ascii") as file:
        next(file)
        for line in file:
            cycle, _, rate, energy, empty = line.rstrip("\r\n").split(";")
            need(not empty and D(cycle) > end, "literal sorted source records")
            end, rate, g = D(cycle), D(rate), Q(energy) * factor
            rows += 1
            zeros += rate <= 0
            if lo <= g <= hi:
                j = min((g - lo) // width, len(lists) - 1)
                lists[j].append(rate)
    need(rows == saved["raw_rows"] and end == D(saved["last_cycle"]) and zeros == saved["nonpositive_rate_rows"],
         "literal specimen totals")
    summaries = []
    for values, bin_card in zip(lists, saved["bins"], strict=True):
        observed = midpoint(values) if values else None
        retained = bin_card["median_rate_mm_per_cycle"]
        need(len(values) == bin_card["count"] and sum(v <= 0 for v in values) == bin_card["nonpositive"]
             and observed == (D(retained) if retained is not None else None), "literal median and bin support")
        summaries.append((len(values), observed))
    return rows, summaries


def check_group(plan, inputs, shared, study):
    methods = plan["methods"]
    lower, width, ref = (D(plan[k]) for k in ("energy_min_J_m2", "energy_bin_width_J_m2", "fit_reference_J_m2"))
    factor = D(plan["comparison_factor"])
    xx = {i: ((lower + (D(i) + D("0.5")) * width) / ref).log10() for i in shared}
    samples = {n: {i: rows[i][1] for i in shared} for n, rows in inputs.items()}
    log = {n: {i: v.log10() for i, v in bins.items() if v > 0} for n, bins in samples.items()}
    results = {m: [] for m in methods}
    total_points = power_laws = 0
    outside = 0
    need(set(study["folds"]) == set(inputs), "complete held-out specimen roster")
    for held, panel in study["folds"].items():
        donors = [n for n in inputs if n != held]
        need(panel["donors"] == donors, "disjoint whole-specimen fold")
        population = 0
        misses = 0
        for i in shared:
            values = [samples[n][i] for n in donors if samples[n][i] > 0]
            if values and samples[held][i] > 0:
                population += 1
                misses += not min(values) <= samples[held][i] <= max(values)
        need(panel["donor_range_scored"] == population and panel["outside_donor_range"] == misses,
             "literal leave-one-specimen-out donor coverage")
        outside += misses
        for name in methods:
            fit = panel["methods"][name]
            errors = []
            if name != methods[-1]:
                c, slope = (D(fit["fit"][key]) for key in ("log10_rate_at_reference", "exponent"))
                moments = [D(0), D(0)]
                positions = set()
                for donor in donors:
                    for i, v in log[donor].items():
                        w = 1 / D(len(log[donor])) if name == methods[0] else samples[donor][i]
                        r = w * (c + slope * xx[i] - v)
                        moments[0] += r
                        moments[1] += r * xx[i]
                        positions.add(i)
                need(len(positions) >= 2 and all(close(q, 0) for q in moments), "donor-only normal equations")
                power_laws += 1
            for i, record in zip(shared, fit["points"], strict=True):
                observed = log[held].get(i)
                if name == methods[-1]:
                    band = [log[n][i] for n in donors if i in log[n]]
                    estimate = midpoint(band) if band else None
                else:
                    estimate = c + slope * xx[i]
                a, b = record["observed_log10"], record["prediction_log10"]
                need(record["bin"] == i and ((a is None and observed is None) or
                                            (a is not None and observed is not None and close(a, observed)))
                     and ((b is None and estimate is None) or (b is not None and estimate is not None and close(b, estimate))),
                     "literal held-out log predictions")
                total_points += 1
                if observed is not None and estimate is not None:
                    errors.append(estimate - observed)
            metric = fit["metrics"]
            need(metric["scored"] == len(errors) and metric["unscored"] == len(shared) - len(errors),
                 "complete scored and unsupported counts")
            if errors:
                n = len(errors)
                mean = sum(map(abs, errors)) / n
                within = sum(abs(v) <= factor.log10() for v in errors)
                need(close(metric["MAE_log10"], mean) and close(metric["mean_signed_log10"], sum(errors) / n)
                     and close(metric["largest_error_factor"], D(10) ** max(map(abs, errors)))
                     and metric["within_factor"] == within, "verified held-out performance summaries")
                results[name].append((mean, within, n))
    for name, values in results.items():
        report = study["summary"][name]
        need(report["within_factor"] == sum(x[1] for x in values) and report["scored"] == sum(x[2] for x in values)
             and ((not values and report["equal_specimen_MAE_log10"] is None) or
                  (values and close(report["equal_specimen_MAE_log10"], sum(x[0] for x in values) / len(values)))),
             "whole-specimen aggregate metrics")
    impossible = 0
    for i in shared:
        lo, hi = min(samples, key=lambda name: samples[name][i]), max(samples, key=lambda name: samples[name][i])
        low, high = samples[lo][i], samples[hi][i]
        card = study["within_bin_spread"][str(i)]
        if low <= 0:
            need(card is None, "nonpositive median retained as unsupported")
        else:
            status = high > low * factor**2
            need(card["lowest_specimen"] == lo and card["highest_specimen"] == hi and close(D(card["required_common_factor"])**2, high / low)
                 and card["factor_two_impossible"] is status, "literal within-bin multiplicative obstruction")
            impossible += status
    return {"forecasts_checked": total_points, "power_laws_verified": power_laws,
            "factor_two_impossible_bins": impossible, "outside_donor_range": outside}


def audit(plan, names, study, pin):
    need(study["freeze_sha256"] == pin and study["study"] == plan["study"]
         and set(study["coupons"]) == set(names), "same frozen coupon roster")
    inputs = {}
    rows = 0
    with localcontext() as ctx:
        ctx.prec = 70
        for name, path in names.items():
            count, bins = audit_input(path, study["coupons"][name], plan)
            inputs[name] = bins
            rows += count
        shared = [i for i, values in enumerate(zip(*inputs.values(), strict=True))
                  if min(n for n, _ in values) >= plan["minimum_rows_per_bin_per_specimen"]]
        need(shared == study["cohort_bins"], "common support uses specimen counts alone")
        attestation = check_group(plan, inputs, shared, study)
    return {"status": "PASS", "raw_rows_independently_checked": rows, "common_bins": len(shared), **attestation}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, names, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    result = audit(plan, names, study, args.freeze_sha256)
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")
