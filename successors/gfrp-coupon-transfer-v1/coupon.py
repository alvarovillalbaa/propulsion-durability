"""Grouped raw intake and leave-one-specimen-out power law comparisons."""

import csv
from decimal import Decimal as D
from statistics import median

HEADER = ["cycles", "crack length [mm]", "dadN [mm/cycle]", "G (plane stress) [N/mm]"]


def need(condition, label):
    if not condition:
        raise ValueError(label)


def scale(plan):
    return 1000 * (1 - D(plan["poisson_ratio"]) ** 2)


def bin_number(value, lower, upper, width):
    if value < lower or value > upper:
        return None
    return min(int((value - lower) // width), (upper - lower) // width - 1)


def parse(path, plan):
    lower, upper, width = (plan[k] for k in ("energy_min_J_m2", "energy_max_J_m2", "energy_bin_width_J_m2"))
    bins = [[] for _ in range((upper - lower) // width)]
    count, previous, nonpositive = 0, D(0), 0
    factor = scale(plan)
    with path.open(encoding="ascii", newline="") as stream:
        records = csv.reader(stream, delimiter=";", strict=True)
        need(next(records) == HEADER, "literal coupon columns and units")
        for r in records:
            need(len(r) == 5 and not r[-1], "literal four fields and terminal separator")
            cycle, length, rate, energy = (D(x.strip()) for x in r[:4])
            need(all(x.is_finite() for x in (cycle, length, rate, energy))
                 and cycle > previous and cycle == cycle.to_integral_value() and energy > 0,
                 "finite ordered cycle rows and positive energy")
            previous = cycle
            count += 1
            nonpositive += rate <= 0
            i = bin_number(energy * factor, lower, upper, width)
            if i is not None:
                bins[i].append(rate)
    return {"raw_rows": count, "nonpositive_rate_rows": nonpositive, "last_cycle": previous,
            "bins": [{"count": len(v), "nonpositive": sum(r <= 0 for r in v), "median_rate_mm_per_cycle": median(v) if v else None}
                     for v in bins]}


def energy_center(plan, i):
    return D(plan["energy_min_J_m2"]) + D(plan["energy_bin_width_J_m2"]) * (D(i) + D("0.5"))


def power_fit(points):
    total = sum(w for x, y, w in points)
    x_mean = sum(w * x for x, y, w in points) / total
    y_mean = sum(w * y for x, y, w in points) / total
    var = sum(w * (x - x_mean) ** 2 for x, y, w in points)
    need(var > 0, "positive donor log-energy variance")
    slope = sum(w * (x - x_mean) * (y - y_mean) for x, y, w in points) / var
    return {"exponent": slope, "log10_rate_at_reference": y_mean - x_mean * slope}


def summarize(rows, factor):
    errors = [r["prediction_log10"] - r["observed_log10"] for r in rows
              if r["prediction_log10"] is not None and r["observed_log10"] is not None]
    if not errors:
        return {"scored": 0, "unscored": len(rows)}
    largest = max(map(abs, errors))
    cutoff = D(factor).log10()
    n = len(errors)
    return {"scored": n, "unscored": len(rows) - n,
            "MAE_log10": sum(map(abs, errors)) / n, "mean_signed_log10": sum(errors) / n,
            "largest_error_factor": D(10) ** largest, "within_factor": sum(abs(e) <= cutoff for e in errors)}


def compare(coupons, plan):
    first = next(iter(coupons.values()))
    shared = [i for i in range(len(first["bins"]))
              if all(v["bins"][i]["count"] >= plan["minimum_rows_per_bin_per_specimen"] for v in coupons.values())]
    need(len(shared) >= 2, "supported common energy cohort")
    energy_log = {i: (energy_center(plan, i) / D(plan["fit_reference_J_m2"])).log10() for i in shared}
    rates = {name: {i: source["bins"][i]["median_rate_mm_per_cycle"] for i in shared}
             for name, source in coupons.items()}
    logs = {name: {i: rate.log10() for i, rate in bins.items() if rate > 0} for name, bins in rates.items()}
    folds = {}
    eq, wt, local = plan["methods"]
    factor = plan["comparison_factor"]
    for target, observations in logs.items():
        names = [n for n in coupons if n != target]
        fits = {eq: power_fit([(energy_log[i], v, D(1) / len(logs[name]))
                               for name in names for i, v in logs[name].items()]),
                wt: power_fit([(energy_log[i], v, rates[name][i]) for name in names for i, v in logs[name].items()])}
        methods = {}
        donor_range = []
        for i in shared:
            available = [logs[n][i] for n in names if i in logs[n]]
            if i in observations and available:
                donor_range.append(min(available) <= observations[i] <= max(available))
        for model in plan["methods"]:
            rows = []
            for i in shared:
                if model == local:
                    available = [logs[n][i] for n in names if i in logs[n]]
                    estimate = median(available) if available else None
                else:
                    fitted = fits[model]
                    estimate = fitted["log10_rate_at_reference"] + fitted["exponent"] * energy_log[i]
                rows.append({"bin": i, "observed_log10": observations.get(i), "prediction_log10": estimate})
            methods[model] = {"points": rows, "metrics": summarize(rows, factor)}
            if model in fits:
                methods[model]["fit"] = fits[model]
        folds[target] = {"donors": names, "methods": methods,
                         "donor_range_scored": len(donor_range), "outside_donor_range": donor_range.count(False)}
    spread = {}
    for i in shared:
        measured = {name: v[i] for name, v in rates.items() if v[i] > 0}
        if len(measured) == len(coupons):
            low, high = min(measured, key=measured.get), max(measured, key=measured.get)
            lo, hi = measured[low], measured[high]
            spread[str(i)] = {"lowest_specimen": low, "highest_specimen": high,
                              "required_common_factor": (hi / lo).sqrt(),
                              "factor_two_impossible": hi > factor * factor * lo}
        else:
            spread[str(i)] = None
    means = {}
    for method in plan["methods"]:
        cases = [fold["methods"][method]["metrics"] for fold in folds.values()]
        eligible = [m["MAE_log10"] for m in cases if m["scored"]]
        means[method] = {"equal_specimen_MAE_log10": sum(eligible) / len(eligible) if eligible else None,
                         "within_factor": sum(m.get("within_factor", 0) for m in cases),
                         "scored": sum(m["scored"] for m in cases)}
    return {"cohort_bins": shared, "folds": folds, "within_bin_spread": spread, "summary": means}
