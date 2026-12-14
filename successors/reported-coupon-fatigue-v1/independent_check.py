"""Data-only Decimal80 reconstruction; imports no project implementation.

Before coordinated source freeze/capture, run only --self-test. Retained data
checks require explicitly reviewed raw pins. Reported stress is an unresolved
coordinate, and every regression here is descriptive rather than a life model.
"""

import argparse
from decimal import Context, Decimal as D, DivisionByZero, InvalidOperation, Overflow, ROUND_HALF_EVEN, localcontext
import hashlib
import json
from pathlib import Path
import re

CONTEXT = Context(prec=80, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
                  capitals=1, clamp=0, flags=[], traps=[InvalidOperation, DivisionByZero, Overflow])
TOLERANCE = D("1e-45")
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z", re.ASCII)
ORIENTATIONS = ("axial", "circumferential")
MODELS = ("pooled", "common_slope_orientation_offset", "separate_slopes")
FACTORS = ("0.45", "0.55", "1/0.55")


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def decimal(token):
    require(type(token) is str and len(token) <= 128 and NUMBER.fullmatch(token), "bounded decimal token required")
    value = D(token)
    require(value.is_finite() and value.copy_abs() <= D("1e30"), "unsupported numerical magnitude")
    return value


def text(value):
    require(value.is_finite(), "nonfinite checker result")
    if value == 0:
        return "0"
    answer = format(+value, "f")
    return answer.rstrip("0").rstrip(".") if "." in answer else answer


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(raw):
    require(type(raw) is bytes and len(raw) <= 2_000_000, "bounded JSON bytes required")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON field")
            result[key] = value
        return result
    result = json.loads(raw, object_pairs_hook=unique)
    canonical(result)
    return result


def gaussian(matrix, vector):
    """Partial-pivot Gaussian elimination, independent of centered-fit formulas."""
    n = len(vector)
    require(n and len(matrix) == n and all(len(row) == n for row in matrix), "square linear system required")
    work = [list(row)+[value] for row, value in zip(matrix, vector)]
    for column in range(n):
        pivot = max(range(column, n), key=lambda index: abs(work[index][column]))
        require(work[pivot][column] != 0, "rank-deficient authored design")
        work[column], work[pivot] = work[pivot], work[column]
        for row in range(column+1, n):
            ratio = work[row][column]/work[column][column]
            work[row][column] = D(0)
            for index in range(column+1, n+1):
                work[row][index] -= ratio*work[column][index]
    coefficients = [D(0)]*n
    for row in range(n-1, -1, -1):
        coefficients[row] = (work[row][-1]-sum((work[row][index]*coefficients[index]
                                               for index in range(row+1, n)), D(0)))/work[row][row]
    return coefficients


def regression(design, response):
    require(design and len(design) == len(response), "complete nonempty design required")
    n, width = len(response), len(design[0])
    require(all(len(row) == width for row in design), "rectangular design required")
    normal = [[sum((row[i]*row[j] for row in design), D(0)) for j in range(width)] for i in range(width)]
    rhs = [sum((row[i]*value for row, value in zip(design, response)), D(0)) for i in range(width)]
    coefficients = gaussian(normal, rhs)
    fitted = [sum((a*b for a, b in zip(row, coefficients)), D(0)) for row in design]
    residuals = [a-b for a, b in zip(response, fitted)]
    sse = sum((value*value for value in residuals), D(0))
    mean = sum(response, D(0))/n
    sst = sum(((value-mean)**2 for value in response), D(0))
    orthogonality = [sum((row[i]*residual for row, residual in zip(design, residuals)), D(0)) for i in range(width)]
    scale = max(D(1), sum((abs(value) for value in response), D(0)),
                max((sum((abs(row[i]*value) for row, value in zip(design, response)), D(0)) for i in range(width)), default=D(0)))
    require(all(abs(value) <= TOLERANCE*scale for value in orthogonality), "independent normal-equation residual differs")
    return {"coefficients": coefficients, "fitted": fitted, "residuals": residuals, "sse": sse,
            "rmse": (sse/n).sqrt(), "r_squared": None if sst == 0 else 1-sse/sst,
            "normal_equation_residuals": orthogonality}


def points(rows, factor=D(1)):
    require(type(rows) is list and rows and factor > 0, "positive authored scale and rows required")
    result, ids = [], set()
    for row in rows:
        require(type(row) is dict and set(row) == {"row_locator", "orientation", "reported_stress_ksi_token", "published_cycles_token", "starred", "mechanical_outcome"}, "exact reported-row fields required")
        require(type(row["row_locator"]) is str and row["row_locator"] and row["row_locator"] not in ids, "unique source-row locator required")
        ids.add(row["row_locator"])
        require(row["orientation"] in ORIENTATIONS and row["starred"] is False and
                row["mechanical_outcome"] == "not_independently_resolved", "unsupported orientation or mechanical-outcome declaration")
        stress, cycles = decimal(row["reported_stress_ksi_token"])*factor, decimal(row["published_cycles_token"])
        require(stress > 0 and cycles > 0, "positive reported coordinates required")
        result.append({"row_locator": row["row_locator"], "orientation": row["orientation"], "cycles": cycles,
                       "x": (cycles/D(100000)).ln(), "y": stress.ln(), "ln_cycles": cycles.ln()})
    require(set(row["orientation"] for row in result) == set(ORIENTATIONS), "both declared orientations required")
    return result


def reconstruct(rows, factor=D(1)):
    pts = points(rows, factor)
    response = [row["y"] for row in pts]
    fits = {}
    for name in MODELS:
        design = []
        for row in pts:
            indicator = D(int(row["orientation"] == "circumferential"))
            design.append([D(1), row["x"]]+([indicator] if name != "pooled" else [])+
                          ([indicator*row["x"]] if name == "separate_slopes" else []))
        fitted = regression(design, response)
        fitted["coefficients"] += [D(0)]*(4-len(fitted["coefficients"]))
        fits[name] = fitted
    common, separate, pooled = (fits[name] for name in ("common_slope_orientation_offset", "separate_slopes", "pooled"))
    scale = max(D(1), pooled["sse"])
    require(separate["sse"] <= common["sse"]+TOLERANCE*scale and
            common["sse"] <= pooled["sse"]+TOLERANCE*scale, "nested RSS hierarchy differs")
    group_sse = D(0)
    for orientation in ORIENTATIONS:
        subset = [row for row in pts if row["orientation"] == orientation]
        fit = regression([[D(1), row["x"]] for row in subset], [row["y"] for row in subset])
        group_sse += fit["sse"]
    require(abs(group_sse-separate["sse"]) <= TOLERANCE*scale, "separate group RSS identity differs")
    if all(value == response[0] for value in response):
        reverse = None
    else:
        reverse = regression([[D(1), row["y"]] for row in pts], [row["ln_cycles"] for row in pts])
        product = pooled["coefficients"][1]*reverse["coefficients"][1]
        require(abs(product-pooled["r_squared"]) <= TOLERANCE, "forward/reverse covariance identity differs")
    lower = max(min(row["cycles"] for row in pts if row["orientation"] == orientation) for orientation in ORIENTATIONS)
    upper = min(max(row["cycles"] for row in pts if row["orientation"] == orientation) for orientation in ORIENTATIONS)
    ratios = {}
    for name in MODELS[1:]:
        curve = []
        if lower <= upper:
            targets = [("overlap_min", lower), ("overlap_max", upper)]
            if lower <= D(100000) <= upper:
                targets.append(("reference", D(100000)))
            a, b, g, interaction = fits[name]["coefficients"]
            for location, cycles in targets:
                x = (cycles/D(100000)).ln()
                curve.append({"location": location, "cycles": cycles, "x": x,
                              "circumferential_over_axial_reported_stress_ratio": (g+interaction*x).exp()})
        ratios[name] = {"status": "overlap" if lower <= upper else "no_overlap", "points": curve}
    return {"points": pts, "models": fits, "reverse": reverse, "orientation_ratios": ratios, "group_sse_sum": group_sse}


def compare_decimal(actual, expected, label, comparisons):
    if expected is None:
        require(actual is None, label+": expected null")
        return
    value = decimal(actual)
    difference = abs(value-expected)
    require(difference <= TOLERANCE, label+": independent absolute numeric mismatch")
    comparisons.append(difference)


def verify_analysis(data, actual):
    """Compare all numerical fields without importing or executing the core.

    The reverse fit is independently solved with response ln(N), then its
    intercept and predictions are shifted by -ln(100000) to compare the core's
    declared response x=ln(N/100000). Slopes, residuals and sums of squares need
    no shift. Independent rows retain source order and compare by identity;
    the core intentionally serializes rows in sorted-locator order.
    """
    for name in ("listed_count", "reported_count", "unknown_unreported_count"):
        require(type(data.get(name)) is int and data[name] >= 0, "integer source denominators required")
        require(actual.get(name) == data[name], "reported/listed denominator differs")
    require(data["reported_count"] == len(data["rows"]) and
            data["listed_count"] == data["reported_count"]+data["unknown_unreported_count"], "incomplete source denominator")
    require(actual["schema_version"] == "reported-coupon-fatigue-analysis/1.0.0" and
            actual["study_id"] == data["study_id"] and actual["numeric_precision"] == 60 and
            decimal(actual["numeric_absolute_tolerance"]) == TOLERANCE and decimal(actual["reference_cycles"]) == 100000,
            "analysis model/precision identity differs")
    require(actual["coordinate_definition"] == {"x": "ln(published_cycles/100000)", "y": "ln(reported_stress_ksi/1ksi)"} and
            actual["orientation_indicator"] == "circumferential=1; axial=0", "declared coordinates differ")
    require(actual["mechanical_outcome"] == "not_independently_resolved" and actual["qualified_fatigue_curve"] is None and
            actual["physical_Miner_damage"] is None and actual["remaining_life"] is None and
            actual["new_measurements"] == 0 and actual["physical_validation"] is False, "physical-evidence boundary changed")
    expected = reconstruct(data["rows"])
    comparisons = []
    compare = lambda a, b, label: compare_decimal(a, b, label, comparisons)
    pts, models = expected["points"], expected["models"]
    lookup = {row["row_locator"]: (i, row) for i, row in enumerate(pts)}
    ordered_ids = sorted(lookup)
    require(actual["orientation_counts"] == {o: sum(row["orientation"] == o for row in pts) for o in ORIENTATIONS}, "orientation denominator differs")
    require(set(actual["models"]) == set(MODELS), "complete three-model denominator required")
    for name in MODELS:
        fitted, provided = models[name], actual["models"][name]
        require(provided["n"] == len(pts) and set(provided["coefficients"]) == {"a", "b", "g", "d"}, "complete model record required")
        for key, value in zip(("a", "b", "g", "d"), fitted["coefficients"]):
            compare(provided["coefficients"][key], value, name+"/"+key)
        a, b, g, interaction = fitted["coefficients"]
        compare(provided["reported_coordinate_exponent_m"]["axial"], -b, name+"/axial exponent")
        compare(provided["reported_coordinate_exponent_m"]["circumferential"], -(b+interaction), name+"/circumferential exponent")
        compare(provided["stress_at_reference_ksi"], a.exp(), name+"/reference geometric stress")
        for key in ("sse", "rmse", "r_squared"):
            compare(provided[key], fitted[key], name+"/"+key)
        require([row["row_locator"] for row in provided["rows"]] == ordered_ids, "model rows absent, duplicated or not canonical")
        for row in provided["rows"]:
            index, point = lookup[row["row_locator"]]
            require(row["orientation"] == point["orientation"], "row orientation changed")
            for key in ("x", "y"):
                compare(row[key], point[key], name+"/"+row["row_locator"]+"/"+key)
            compare(row["predicted_log_stress"], fitted["fitted"][index], name+"/prediction/"+row["row_locator"])
            compare(row["residual_log_stress"], fitted["residuals"][index], name+"/residual/"+row["row_locator"])
    direction = actual["direction_sensitivity"]
    require(direction["response"] == "ln(published_cycles/100000)" and
            direction["predictor"] == "ln(reported_stress_ksi/1ksi)", "reverse-response coordinates differ")
    reverse, provided = expected["reverse"], direction["x_response"]
    shift = D(100000).ln()
    if reverse is None:
        require(provided["status"] == "undefined_constant_stress" and provided["rows"] == [] and
                all(provided[key] is None for key in ("intercept", "slope", "sse", "rmse", "r_squared")), "undefined reverse fit was promoted")
        require(all(direction[key] is None for key in ("slope_product", "pooled_r_squared", "product_minus_r_squared")), "undefined reverse diagnostic was promoted")
    else:
        require(provided["status"] == "fitted", "reverse response fit missing")
        compare(provided["intercept"], reverse["coefficients"][0]-shift, "reverse/explicit normalized intercept")
        compare(provided["slope"], reverse["coefficients"][1], "reverse/slope")
        for key in ("sse", "rmse", "r_squared"):
            compare(provided[key], reverse[key], "reverse/"+key)
        require([row["row_locator"] for row in provided["rows"]] == ordered_ids, "reverse row denominator differs")
        for row in provided["rows"]:
            index, point = lookup[row["row_locator"]]
            compare(row["predicted_x"], reverse["fitted"][index]-shift, "reverse/explicit normalized prediction/"+point["row_locator"])
            compare(row["residual_x"], reverse["residuals"][index], "reverse/residual/"+point["row_locator"])
        product = models["pooled"]["coefficients"][1]*reverse["coefficients"][1]
        compare(direction["slope_product"], product, "response-direction slope product")
        compare(direction["pooled_r_squared"], models["pooled"]["r_squared"], "response-direction pooled R2")
        compare(direction["product_minus_r_squared"], product-models["pooled"]["r_squared"], "response-direction identity residual")
    inverse = direction["inverse_stress_fit"]
    a, b = models["pooled"]["coefficients"][:2]
    constant_stress = all(row["y"] == pts[0]["y"] for row in pts)
    if b == 0 or constant_stress:
        require(inverse == {"status": "undefined_zero_forward_slope", "intercept": None, "slope": None}, "undefined inverse was promoted")
    else:
        require(inverse["status"] == "defined", "algebraic inverse missing")
        compare(inverse["intercept"], -a/b, "inverse/normalized intercept")
        compare(inverse["slope"], 1/b, "inverse/slope")
    require(set(actual["orientation_ratios"]) == set(MODELS[1:]), "orientation-ratio model denominator differs")
    for name in MODELS[1:]:
        ratio, provided = expected["orientation_ratios"][name], actual["orientation_ratios"][name]
        require(provided["status"] == ratio["status"] and
                [p["location"] for p in provided["points"]] == [p["location"] for p in ratio["points"]], "overlap locations differ")
        for old, new in zip(ratio["points"], provided["points"]):
            for key in ("cycles", "x", "circumferential_over_axial_reported_stress_ratio"):
                compare(new[key], old[key], name+"/overlap/"+key)
    diagnostics = actual["diagnostics"]
    mean_y = sum((p["y"] for p in pts), D(0))/len(pts)
    compare(diagnostics["pooled_total_sst"], sum(((p["y"]-mean_y)**2 for p in pts), D(0)), "pooled total SST")
    largest = D(0)
    for name in MODELS:
        old, new = models[name]["normal_equation_residuals"], diagnostics["normal_equation_residuals"][name]
        require(len(new) == len(old), "normal-equation column denominator differs")
        for i, (a, b) in enumerate(zip(new, old)):
            compare(a, b, name+"/normal-equation/"+str(i))
            largest = max(largest, abs(decimal(a)))
    compare(diagnostics["maximum_absolute_normal_equation_residual"], largest, "maximum normal-equation residual")
    compare(diagnostics["separate_minus_sum_group_sse"], models["separate_slopes"]["sse"]-expected["group_sse_sum"], "independent group RSS closure")
    require(diagnostics["nested_sse_nonincreasing"] is True and diagnostics["passed"] is True and
            actual["numeric_checks_passed"] is True, "core reports a retained numerical failure")
    require([row["factor_token"] for row in actual["rescaling_checks"]] == list(FACTORS), "complete common-scale denominator required")
    for row in actual["rescaling_checks"]:
        factor = D(1)/D("0.55") if row["factor_token"] == "1/0.55" else D(row["factor_token"])
        compare(row["factor"], factor, "common-scale/factor")
        scaled = reconstruct(data["rows"], factor)
        differences = []
        for name in MODELS:
            old, new = models[name], scaled["models"][name]
            for index in range(4):
                differences.append(abs(new["coefficients"][index]-old["coefficients"][index]-(factor.ln() if index == 0 else 0)))
            differences.append(abs(new["coefficients"][0].exp()-old["coefficients"][0].exp()*factor))
            for key in ("sse", "rmse", "r_squared"):
                if old[key] is not None:
                    differences.append(abs(new[key]-old[key]))
            differences.extend(abs(a-b) for a, b in zip(old["residuals"], new["residuals"]))
        if reverse is not None:
            new = scaled["reverse"]
            differences.append(abs(new["coefficients"][0]-(reverse["coefficients"][0]-reverse["coefficients"][1]*factor.ln())))
            differences.append(abs(new["coefficients"][1]-reverse["coefficients"][1]))
            differences.extend(abs(new[key]-reverse[key]) for key in ("sse", "rmse", "r_squared"))
        for name in MODELS[1:]:
            differences.extend(abs(old["circumferential_over_axial_reported_stress_ratio"]-new["circumferential_over_axial_reported_stress_ratio"])
                               for old, new in zip(expected["orientation_ratios"][name]["points"], scaled["orientation_ratios"][name]["points"]))
        compare(row["maximum_absolute_difference"], max(differences), "common-scale/maximum invariant residual")
        require(row["passed"] is True and 0 <= decimal(row["maximum_absolute_difference"]) <= TOLERANCE, "common-scale check failed")
    return {"numeric_comparisons": len(comparisons), "maximum_absolute_difference": text(max(comparisons, default=D(0))),
            "reported_rows_checked": len(pts), "orientation_counts": actual["orientation_counts"],
            "reverse_coordinate_adapter": "Independent response ln(N), followed by subtracting ln(100000) from intercept and predictions; compare normalized x. Residuals, slope, RSS and R2 are unchanged.",
            "row_identity": "Independent residuals computed in original data order; core sorted-locator output checked one-to-one without dropping rows."}


def capture_check(data_path, result_path, freeze_path, expected_data_sha, expected_result_sha, expected_freeze_sha):
    raw_data, raw_result, raw_freeze = data_path.read_bytes(), result_path.read_bytes(), freeze_path.read_bytes()
    for raw, expected, label in ((raw_data, expected_data_sha, "data"), (raw_result, expected_result_sha, "result"), (raw_freeze, expected_freeze_sha, "freeze")):
        require(type(expected) is str and re.fullmatch(r"[a-f0-9]{64}", expected) and sha(raw) == expected,
                "externally reviewed "+label+" raw binding differs")
    frozen = json_bytes(raw_freeze)
    stage = freeze_path.parent.resolve()
    mandatory = {"reported_fatigue.py", "study.py", "tests/test_reported_fatigue.py", "README.md", "protocol.json", "data.json", "source-audit.md", "independent_check.py"}
    require(type(frozen.get("files")) is dict and mandatory <= set(frozen["files"]), "source freeze lacks mandatory scientific files")
    for name, expected in frozen["files"].items():
        require(type(name) is str and not Path(name).is_absolute() and ".." not in Path(name).parts, "unsupported source locator")
        path = (stage/name).resolve()
        require(path.is_relative_to(stage) and sha(path.read_bytes()) == expected, "frozen source file differs: "+name)
    require(data_path.resolve() == stage/"data.json" and frozen["files"]["data.json"] == expected_data_sha,
            "reviewed source data differs from source freeze")
    require(sha(Path(__file__).read_bytes()) == frozen["files"]["independent_check.py"], "checker is not the frozen implementation")
    data, result = json_bytes(raw_data), json_bytes(raw_result)
    require(result["schema_version"] == "reported-coupon-fatigue-study/1.0.0" and result["study_id"] == data["study_id"] == "AE05-reported-coupon-fatigue-v1" and
            result["freeze_sha256"] == expected_freeze_sha and result["source_sha256"] == frozen["files"] and
            result["data_file_sha256"] == expected_data_sha and result["protocol_file_sha256"] == frozen["files"]["protocol.json"], "first result source identity differs")
    require(result["evidence_class"] == "descriptive_published_coordinates" and result["new_measurements"] == 0 and
            result["physical_validation"] is False, "result evidence boundary changed")
    require(data["listed_count"] == 20 and data["reported_count"] == 18 and data["unknown_unreported_count"] == 2 and
            result["status"] == "complete", "incomplete first capture retained; no full scientific PASS available")
    with localcontext(CONTEXT.copy()):
        checked = verify_analysis(data, result["analysis"])
    require(checked["orientation_counts"] == {"axial": 10, "circumferential": 8}, "registered orientation denominator differs")
    return {"status": "PASS_INDEPENDENT_REPORTED_COORDINATE_RECONSTRUCTION", "decimal_precision": 80,
            "absolute_numeric_tolerance": "1e-45", "data_raw_sha256": expected_data_sha,
            "first_result_raw_sha256": expected_result_sha, "source_freeze_raw_sha256": expected_freeze_sha,
            "checker_raw_sha256": sha(Path(__file__).read_bytes()), "frozen_files_checked": len(frozen["files"]),
            "listed_count": 20, "reported_count": 18, "unknown_unreported_count": 2, **checked,
            "project_implementation_imports": False,
            "scope": "Independent Decimal80 design-matrix normal equations and signed reported-coordinate regression checks only. No stress-basis resolution, missing-outcome inference, physical failure/life/damage, population interval, empirical confirmation or published-curve reproduction."}


def fixture(xs=("-2", "0", "2"), stress_offset=D(0), circ_offset=D(0), circ_interaction=D(0), noise=False):
    """Entirely authored algebraic coordinates; no source data is loaded."""
    rows = []
    for orientation in ORIENTATIONS:
        for i, token in enumerate(xs):
            x = D(token); indicator = D(int(orientation == "circumferential"))
            y = D(3)-x/2+stress_offset+indicator*(circ_offset+circ_interaction*x)
            if noise and i == len(xs)-1:
                y += D("0.1")
            rows.append({"row_locator": "authored/"+orientation+"/"+str(i), "orientation": orientation,
                         "reported_stress_ksi_token": text(y.exp()), "published_cycles_token": text(D(100000)*x.exp()),
                         "starred": False, "mechanical_outcome": "not_independently_resolved"})
    return rows


def self_test():
    checks = 0
    with localcontext(CONTEXT.copy()):
        for offset, interaction in ((D(0), D(0)), (D("0.2"), D(0)), (D("0.2"), D("0.1"))):
            answer = reconstruct(fixture(circ_offset=offset, circ_interaction=interaction))
            coefficients = answer["models"]["separate_slopes"]["coefficients"]
            require(all(abs(a-b) < D("1e-70") for a, b in zip(coefficients, (D(3), D("-0.5"), offset, interaction))), "authored interaction oracle differs")
            checks += 4
        noisy = fixture(circ_offset=D("0.2"), circ_interaction=D("0.1"), noise=True)
        base = reconstruct(noisy)
        reverse = reconstruct(list(reversed(noisy)))
        for name in MODELS:
            for a, b in zip(base["models"][name]["coefficients"], reverse["models"][name]["coefficients"]):
                require(abs(a-b) < D("1e-70"), "row-order oracle differs"); checks += 1
        for token in FACTORS:
            factor = D(1)/D("0.55") if token == "1/0.55" else D(token)
            scaled = reconstruct(noisy, factor)
            for name in MODELS:
                old, new = base["models"][name], scaled["models"][name]
                for index in range(4):
                    expected = old["coefficients"][index]+(factor.ln() if index == 0 else 0)
                    require(abs(new["coefficients"][index]-expected) < D("1e-70"), "common-scale coefficient oracle differs"); checks += 1
                require(abs(old["sse"]-new["sse"]) < D("1e-70"), "common-scale RSS oracle differs"); checks += 1
        # Exact independent covariance oracle in log coordinates.
        fit = regression([[D(1), D(x)] for x in (0, 1, 2)], [D(0), D(-1), D(-1)])
        back = regression([[D(1), D(y)] for y in (0, -1, -1)], [D(0), D(1), D(2)])
        require(abs(fit["coefficients"][1]-D("-0.5")) < D("1e-70") and
                abs(back["coefficients"][1]-D("-1.5")) < D("1e-70") and
                abs(fit["r_squared"]-D("0.75")) < D("1e-70"), "independent response-direction oracle differs")
        checks += 3
        for matrix, vector in (([[D(1), D(1)]], [D(1), D(1)]),
                               ([[D(1), D(1)], [D(1), D(1)]], [D(1), D(1)])):
            try:
                gaussian(matrix, vector)
            except AssertionError:
                checks += 1
            else:
                raise AssertionError("malformed linear-system probe accepted")
    return {"status": "PASS_AUTHORED_FIXTURES_ONLY", "checks": checks, "decimal_precision": 80,
            "reported_source_rows_loaded": 0, "project_implementation_imports": False,
            "scope": "Authored arithmetic, orientation, order, direction and common-scale fixtures; no main data or physical life inference."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--data", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--expected-data-sha256")
    parser.add_argument("--expected-result-sha256")
    parser.add_argument("--expected-freeze-sha256")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.self_test:
        require(not any((args.data, args.result, args.freeze, args.out)), "authored self-test must not access capture inputs")
        result = self_test()
    else:
        require(all((args.data, args.result, args.freeze)), "explicit reviewed capture paths required")
        try:
            result = capture_check(args.data, args.result, args.freeze, args.expected_data_sha256,
                                   args.expected_result_sha256, args.expected_freeze_sha256)
        except Exception as exc:
            result = {"status": "FAIL_INDEPENDENT_RECONSTRUCTION", "checker_raw_sha256": sha(Path(__file__).read_bytes()),
                      "error_type": type(exc).__name__, "reason": str(exc), "project_implementation_imports": False,
                      "expected_data_sha256": args.expected_data_sha256, "expected_result_sha256": args.expected_result_sha256,
                      "expected_freeze_sha256": args.expected_freeze_sha256,
                      "scope": "Retained failed check; no full scientific or physical-validation PASS."}
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(canonical(result)+b"\n")
    print(canonical(result).decode())
    return 1 if result["status"].startswith("FAIL") else 0


if __name__ == "__main__":
    raise SystemExit(main())
