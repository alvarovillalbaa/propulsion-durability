"""Descriptive regression of reported coupon coordinates, not a fatigue law."""

from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
import re


VERSION = "reported-coupon-fatigue-analysis/1.0.0"
CONTEXT = Context(prec=60, rounding=ROUND_HALF_EVEN, Emin=-999999,
                  Emax=999999, capitals=1, clamp=0, flags=[], traps=[])
ZERO, ONE = Decimal(0), Decimal(1)
REFERENCE_CYCLES = Decimal(100000)
TOLERANCE = Decimal("1e-45")
ORIENTATIONS = ("axial", "circumferential")
FACTOR_TOKENS = ("0.45", "0.55", "1/0.55")
TOKEN = re.compile(r"[+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(token):
    require(isinstance(token, str) and len(token) <= 128 and TOKEN.fullmatch(token),
            "positive finite decimal-string token required")
    value = Decimal(token)
    require(value.is_finite() and value > 0 and abs(value.adjusted()) <= 1000,
            "positive finite source value outside supported arithmetic domain")
    return value


def text(value):
    require(value.is_finite(), "nonfinite numerical result")
    return "0" if value == 0 else str(+value)


def mean(values):
    return sum(values, ZERO) / Decimal(len(values))


def moments(points):
    mx, my = mean([p["x"] for p in points]), mean([p["y"] for p in points])
    xx = sum(((p["x"] - mx) ** 2 for p in points), ZERO)
    xy = sum(((p["x"] - mx) * (p["y"] - my) for p in points), ZERO)
    yy = sum(((p["y"] - my) ** 2 for p in points), ZERO)
    return mx, my, xx, xy, yy


def coordinates(data):
    require(isinstance(data, dict) and isinstance(data.get("study_id"), str), "study_id required")
    rows = data.get("rows")
    require(isinstance(rows, list) and rows, "nonempty reported rows required")
    for name in ("listed_count", "reported_count", "unknown_unreported_count"):
        require(type(data.get(name)) is int and data[name] >= 0, "nonnegative integer counts required")
    require(data["reported_count"] == len(rows) and
            data["listed_count"] == len(rows) + data["unknown_unreported_count"],
            "declared denominator differs from retained rows")
    ids, points = set(), []
    for row in rows:
        require(isinstance(row, dict), "row object required")
        locator = row.get("row_locator")
        require(isinstance(locator, str) and 0 < len(locator) <= 200 and locator not in ids,
                "unique nonempty row_locator required")
        ids.add(locator)
        orientation = row.get("orientation")
        require(orientation in ORIENTATIONS, "unsupported orientation")
        require(row.get("starred") is False, "starred or unknown censoring status not supported by coordinate subset")
        require(row.get("mechanical_outcome") == "not_independently_resolved",
                "mechanical outcome must remain not_independently_resolved")
        stress = number(row.get("reported_stress_ksi_token"))
        cycles = number(row.get("published_cycles_token"))
        points.append({"row_locator": locator, "orientation": orientation,
                       "stress": stress, "cycles": cycles,
                       "x": (cycles / REFERENCE_CYCLES).ln(), "y": stress.ln()})
    # Sorting removes summation-order dependence without dropping a source row.
    points.sort(key=lambda p: p["row_locator"])
    for orientation in ORIENTATIONS:
        group = [p for p in points if p["orientation"] == orientation]
        require(len(group) >= 2 and moments(group)[2] > 0,
                "each orientation requires at least two distinct cycle coordinates")
    return points


def fits(points):
    groups = [[p for p in points if p["orientation"] == o] for o in ORIENTATIONS]
    m = [moments(group) for group in groups]
    mx, my, xx, xy, sst = moments(points)
    require(xx > 0, "cycle coordinates have zero spread")
    pooled_b = xy / xx
    common_b = (m[0][3] + m[1][3]) / (m[0][2] + m[1][2])
    group_b = [v[3] / v[2] for v in m]
    group_a = [v[1] - b * v[0] for v, b in zip(m, group_b)]
    coefficients = {
        "pooled": (my - pooled_b * mx, pooled_b, ZERO, ZERO),
        "common_slope_orientation_offset":
            (m[0][1] - common_b * m[0][0], common_b,
             (m[1][1] - common_b * m[1][0]) - (m[0][1] - common_b * m[0][0]), ZERO),
        "separate_slopes": (group_a[0], group_b[0], group_a[1] - group_a[0], group_b[1] - group_b[0]),
    }
    output = {}
    for name, (a, b, g, d) in coefficients.items():
        rows, residuals = [], []
        for point in points:
            indicator = ONE if point["orientation"] == "circumferential" else ZERO
            prediction = a + b * point["x"] + indicator * (g + d * point["x"])
            residual = point["y"] - prediction
            residuals.append(residual)
            rows.append({"row_locator": point["row_locator"], "orientation": point["orientation"],
                         "x": text(point["x"]), "y": text(point["y"]),
                         "predicted_log_stress": text(prediction), "residual_log_stress": text(residual)})
        sse = sum((r * r for r in residuals), ZERO)
        output[name] = {"n": len(points), "coefficients": dict(zip(("a", "b", "g", "d"), map(text, (a, b, g, d)))),
                        "reported_coordinate_exponent_m": {"axial": text(-b), "circumferential": text(-(b + d))},
                        "stress_at_reference_ksi": text(a.exp()), "sse": text(sse),
                        "rmse": text((sse / Decimal(len(points))).sqrt()),
                        "r_squared": text(ONE - sse / sst) if sst > 0 else None, "rows": rows}
    return output, m, sst


def direction(points, models):
    mx, my, xx, xy, yy = moments(points)
    a, b = (Decimal(models["pooled"]["coefficients"][k]) for k in ("a", "b"))
    inverse = {"status": "defined" if b else "undefined_zero_forward_slope",
               "intercept": text(-a / b) if b else None,
               "slope": text(ONE / b) if b else None}
    if yy == 0:
        return {"response": "ln(published_cycles/100000)", "predictor": "ln(reported_stress_ksi/1ksi)",
                "x_response": {"status": "undefined_constant_stress", "intercept": None,
                               "slope": None, "sse": None, "rmse": None, "r_squared": None, "rows": []},
                "inverse_stress_fit": inverse, "slope_product": None,
                "pooled_r_squared": None, "product_minus_r_squared": None}
    slope = xy / yy
    intercept = mx - slope * my
    residuals, rows = [], []
    for point in points:
        prediction = intercept + slope * point["y"]
        residual = point["x"] - prediction
        residuals.append(residual)
        rows.append({"row_locator": point["row_locator"], "predicted_x": text(prediction),
                     "residual_x": text(residual)})
    sse = sum((r * r for r in residuals), ZERO)
    r2 = Decimal(models["pooled"]["r_squared"])
    return {"response": "ln(published_cycles/100000)", "predictor": "ln(reported_stress_ksi/1ksi)",
            "x_response": {"status": "fitted", "intercept": text(intercept), "slope": text(slope),
                           "sse": text(sse), "rmse": text((sse / Decimal(len(points))).sqrt()),
                           "r_squared": text(ONE - sse / xx), "rows": rows},
            "inverse_stress_fit": inverse, "slope_product": text(b * slope),
            "pooled_r_squared": text(r2), "product_minus_r_squared": text(b * slope - r2)}


def ratios(points, models):
    groups = [[p for p in points if p["orientation"] == o] for o in ORIENTATIONS]
    low = max(min(p["cycles"] for p in group) for group in groups)
    high = min(max(p["cycles"] for p in group) for group in groups)
    locations = [("overlap_min", low), ("overlap_max", high)] if low <= high else []
    if low <= REFERENCE_CYCLES <= high:
        locations.append(("reference", REFERENCE_CYCLES))
    result = {}
    for name in ("common_slope_orientation_offset", "separate_slopes"):
        g, d = (Decimal(models[name]["coefficients"][k]) for k in ("g", "d"))
        result[name] = {"status": "overlap" if locations else "no_overlap", "points": [
            {"location": label, "cycles": text(n), "x": text((n / REFERENCE_CYCLES).ln()),
             "circumferential_over_axial_reported_stress_ratio": text((g + d * (n / REFERENCE_CYCLES).ln()).exp())}
            for label, n in locations]}
    return result


def diagnostics(points, models, group_moments, sst):
    orthogonality = {}
    for name, model in models.items():
        residuals = [Decimal(row["residual_log_stress"]) for row in model["rows"]]
        columns = [[ONE for _ in points], [p["x"] for p in points]]
        if name != "pooled":
            columns.append([ONE if p["orientation"] == "circumferential" else ZERO for p in points])
        if name == "separate_slopes":
            columns.append([p["x"] if p["orientation"] == "circumferential" else ZERO for p in points])
        orthogonality[name] = [text(sum((r * x for r, x in zip(residuals, column)), ZERO)) for column in columns]
    group_sse = sum((v[4] - v[3] * v[3] / v[2] for v in group_moments), ZERO)
    hierarchy = (Decimal(models["separate_slopes"]["sse"]) <= Decimal(models["common_slope_orientation_offset"]["sse"]) + TOLERANCE and
                 Decimal(models["common_slope_orientation_offset"]["sse"]) <= Decimal(models["pooled"]["sse"]) + TOLERANCE)
    group_difference = Decimal(models["separate_slopes"]["sse"]) - group_sse
    max_orthogonal = max(abs(Decimal(v)) for values in orthogonality.values() for v in values)
    return {"pooled_total_sst": text(sst), "normal_equation_residuals": orthogonality,
            "maximum_absolute_normal_equation_residual": text(max_orthogonal),
            "nested_sse_nonincreasing": hierarchy, "separate_minus_sum_group_sse": text(group_difference),
            "passed": hierarchy and abs(group_difference) <= TOLERANCE and max_orthogonal <= TOLERANCE}


def rescaling(points, baseline, reverse, baseline_ratios):
    results = []
    for token, factor in zip(FACTOR_TOKENS, (Decimal("0.45"), Decimal("0.55"), ONE / Decimal("0.55"))):
        shift = factor.ln()
        scaled = [dict(p, y=p["y"] + shift) for p in points]
        models = fits(scaled)[0]
        scaled_reverse = direction(scaled, models)
        differences = []
        for name, old in baseline.items():
            new = models[name]
            for key in ("a", "b", "g", "d"):
                expected = Decimal(old["coefficients"][key]) + (shift if key == "a" else ZERO)
                differences.append(abs(Decimal(new["coefficients"][key]) - expected))
            differences.append(abs(Decimal(new["stress_at_reference_ksi"]) - Decimal(old["stress_at_reference_ksi"]) * factor))
            for key in ("sse", "rmse", "r_squared"):
                if old[key] is not None:
                    differences.append(abs(Decimal(new[key]) - Decimal(old[key])))
            differences.extend(abs(Decimal(a["residual_log_stress"]) - Decimal(b["residual_log_stress"]))
                               for a, b in zip(old["rows"], new["rows"]))
        if reverse["x_response"]["status"] == "fitted":
            old, new = reverse["x_response"], scaled_reverse["x_response"]
            differences.append(abs(Decimal(new["intercept"]) - (Decimal(old["intercept"]) - Decimal(old["slope"]) * shift)))
            for key in ("slope", "sse", "rmse", "r_squared"):
                differences.append(abs(Decimal(new[key]) - Decimal(old[key])))
        scaled_ratios = ratios(scaled, models)
        for name, old in baseline_ratios.items():
            differences.extend(abs(Decimal(a["circumferential_over_axial_reported_stress_ratio"]) -
                                   Decimal(b["circumferential_over_axial_reported_stress_ratio"]))
                               for a, b in zip(old["points"], scaled_ratios[name]["points"]))
        maximum = max(differences)
        results.append({"factor_token": token, "factor": text(factor),
                        "maximum_absolute_difference": text(maximum), "passed": maximum <= TOLERANCE})
    return results


def analyze(data):
    """Retain every admitted row; fit source coordinates without outcome inference."""
    with localcontext(CONTEXT):
        points = coordinates(data)
        models, group_moments, sst = fits(points)
        reverse = direction(points, models)
        orientation_ratios = ratios(points, models)
        checks = diagnostics(points, models, group_moments, sst)
        scaling = rescaling(points, models, reverse, orientation_ratios)
        product_ok = (reverse["product_minus_r_squared"] is None or
                      abs(Decimal(reverse["product_minus_r_squared"])) <= TOLERANCE)
        return {"schema_version": VERSION, "study_id": data["study_id"], "numeric_precision": 60,
                "numeric_absolute_tolerance": text(TOLERANCE), "reference_cycles": text(REFERENCE_CYCLES),
                "coordinate_definition": {"x": "ln(published_cycles/100000)", "y": "ln(reported_stress_ksi/1ksi)"},
                "orientation_indicator": "circumferential=1; axial=0",
                "listed_count": data["listed_count"], "reported_count": len(points),
                "unknown_unreported_count": data["unknown_unreported_count"],
                "orientation_counts": {o: sum(p["orientation"] == o for p in points) for o in ORIENTATIONS},
                "models": models, "direction_sensitivity": reverse, "orientation_ratios": orientation_ratios,
                "rescaling_checks": scaling, "diagnostics": checks,
                "numeric_checks_passed": checks["passed"] and product_ok and all(row["passed"] for row in scaling),
                "mechanical_outcome": "not_independently_resolved", "qualified_fatigue_curve": None,
                "physical_Miner_damage": None, "remaining_life": None,
                "new_measurements": 0, "physical_validation": False,
                "interpretation": "Descriptive reported-coordinate OLS; no failure, life, damage, allowable or model-winner claim."}
