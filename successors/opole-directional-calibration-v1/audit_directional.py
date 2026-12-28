"""Verify exact directional bounds using inequalities on the pinned rows."""

from collections import Counter
from fractions import Fraction as Q
import json

from run_directional import ARMS, encode, need, summarize


def decode(value):
    return Q(value) if value is not None else None


def minimum_factor(records, k, side, arm, saved):
    checked = {}
    for row in records:
        lower, upper = [anchor[0] for anchor in row["anchors"]]
        if not row["event"] or (arm == "matched" and (lower is None or upper is None)):
            continue
        if side == 0 and lower is not None:
            checked[row["row"]] = lower**2, k*row["cycles"]**2
        if side == 1 and upper is not None:
            checked[row["row"]] = row["cycles"]**2, k*upper**2
    bound = decode(saved["expansion_squared"])
    need(len(checked) == saved["failure_count"], "complete eligible calibration record")
    if not checked:
        need(bound is None and saved["active_row"] is None, "unobserved endpoint abstains")
        return None
    need(bound is not None and bound >= 1 and saved["active_row"] in checked, "supported endpoint factor")
    need(all(a <= bound*b for a, b in checked.values()), "calibration endpoint includes every observed failure")
    a, b = checked[saved["active_row"]]
    need(bound == 1 or a == bound*b, "exact minimal expansion at the active failure")
    return bound


def literal_bounds(row, k, factors):
    lower, upper = (x[0] for x in row["anchors"])
    left, right = factors
    l = Q(lower**2, left*k) if left is not None and lower is not None else None
    u = Q(upper**2)*right*k if right is not None and upper is not None else None
    if l is not None and u is not None:
        need(l <= u, "ordered fatigue-life bounds")
    return l, u


def literal_classification(event, cycles, l, u):
    n = Q(cycles)**2
    above = u is not None and u < n
    if event:
        if above:
            return "above_upper"
        if l is not None and n < l:
            return "below_lower"
        return {(True, True): "contained", (False, False): "unavailable"}.get(
            (l is not None, u is not None), "partial")
    if u is None:
        return "runout_open"
    return "runout_excluded" if above else "runout_compatible"


def audit(source, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()) and saved["folds"].keys() == source["folds"].keys(),
         "same sealed source and materials")
    stats = Counter()
    for material, grouped in source["folds"].items():
        need(grouped.keys() == saved["folds"][material].keys(), "complete programme roster")
        for held, fold in grouped.items():
            trial = saved["folds"][material][held]
            need(set(trial) == set(ARMS), "both directional arms")
            programmes = fold["calibration_programmes"]
            eval_rows, training = ({r["row"] for r in fold["evaluation"]}, set(fold["training_rows"]))
            cal_sets = [{r["row"] for r in fold["calibration"][p]["observations"]} for p in programmes]
            need(len(programmes) == 2 and held not in programmes
                 and len(set.union(training, eval_rows, *cal_sets)) == len(training)+len(eval_rows)+sum(map(len, cal_sets)),
                 "unchanged disjoint programme roles")
            stats["calibration_row_assignments"] += sum(map(len, cal_sets))
            stats["held_out_rows"] += len(eval_rows)
            stats["runouts"] += sum(not r["event"] for r in fold["evaluation"])
            stats["programme_folds"] += 1
            k, sym = Q(fold["factor_squared"]), decode(fold["expansion_squared"])
            for arm, card in trial.items():
                need(set(card["calibration"]) == set(programmes), "same two calibration programmes")
                by_programme = []
                for p in programmes:
                    reports = card["calibration"][p]
                    need(len(reports) == 2, "both endpoint certificates retained")
                    by_programme.append([minimum_factor(fold["calibration"][p]["observations"], k, side, arm, reports[side])
                                         for side in range(2)])
                    stats["endpoint_calibration_certificates"] += 2
                factors = tuple(max(values) if all(x is not None for x in values) else None
                                for values in zip(*by_programme, strict=True))
                need(tuple(map(decode, card["factors_squared"])) == factors, "applied factors from both programmes")
                if arm == "matched":
                    need((factors == (None, None) if sym is None else max(factors) == sym),
                         "intersected symmetric calibration exactly recovered")
                for row, output in zip(fold["evaluation"], card["evaluation"], strict=True):
                    target = literal_bounds(row, k, factors)
                    need(output["row"] == row["row"] and tuple(map(decode, output["life_bounds_squared"])) == target,
                         "literal held-out life endpoints")
                    expected = literal_classification(row["event"], row["cycles"], *target)
                    need(output["classification"] == expected, "literal held-out classification")
                    if arm == "matched" and sym is not None and expected == "contained":
                        need(row["calibrated_status"] == "contained", "asymmetric interval cannot add symmetric containment")
                    stats["prediction_records"] += 1
    need(stats == Counter(programme_folds=23, calibration_row_assignments=600, held_out_rows=300, runouts=14,
                          endpoint_calibration_certificates=184, prediction_records=600)
         and saved["summary"] == json.loads(encode(summarize(saved["folds"], source))), "complete audited outcomes")
    return {"status": "PASS", "counts": dict(stats)}
