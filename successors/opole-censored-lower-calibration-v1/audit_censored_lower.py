"""Verify exact censoring bounds independently of the score construction."""

from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q

from run_censored_lower import need


def decode(value):
    return Q(value) if value is not None else None


def verify_programme(rows, k, saved):
    failures, stops = {}, {}
    for row in rows:
        anchor, _ = row["anchors"][0]
        if anchor is not None:
            target = failures if row["event"] else stops
            target[row["row"]] = Q(anchor) ** 2, k * Q(row["cycles"]) ** 2
    need(len(failures) == saved["supported_failures"] and len(stops) == saved["supported_runouts"],
         "all lower-anchor observations counted according to their event flags")
    previous = decode(saved["failure_only_expansion_squared"])
    binding = saved["active_failure_row"]
    if failures:
        need(previous is not None and previous >= 1 and binding in failures, "supported failure-only maximum")
        for numerator, denominator in failures.values():
            need(numerator <= previous * denominator, "failure-only expansion covers exact lives")
        x, y = failures[binding]
        need(previous == 1 or x == previous * y, "active failure establishes exact minimum expansion")
    else:
        need(previous is None and binding is None, "no failure-only evidence")
    if not (failures or stops):
        need(saved["expansion_range_squared"] is None and saved["active_stop_row"] is None,
             "absent calibration support")
        return previous, None
    low, high = map(Q, saved["expansion_range_squared"])
    need(low == (previous if previous is not None else 1) and high >= low, "sharp feasible lower expansion")
    need(all(x <= high * y for x, y in stops.values()), "upper expansion covers every possible runout life")
    active = saved["active_stop_row"]
    if high > low:
        need(active in stops, "an observed stop must determine any wider expansion")
        x, y = stops[active]
        need(x == y * high, "upper expansion attained at a survival boundary")
    else:
        need(active is None, "no stop controls the sharp maximum")
    return previous, (low, high)


def audit(source, baseline, result, marker):
    need(all(result[k] == v for k, v in marker.items())
         and result["folds"].keys() == source["folds"].keys() == baseline["folds"].keys(), "complete sealed study")
    checked = Counter()
    for material, groups in source["folds"].items():
        need(groups.keys() == result["folds"][material].keys() == baseline["folds"][material].keys(),
             "each recorded programme appears")
        summary = Counter()
        held_ids = []
        for held, fold in groups.items():
            k = Q(fold["factor_squared"])
            trial = result["folds"][material][held]
            old_trial = baseline["folds"][material][held]["endpoint_inclusive"]
            names = fold["calibration_programmes"]
            need(k >= 1 and len(names) == len(set(names)) == 2 and held not in names and
                 set(names) == trial["calibration"].keys(), "same fixed train and calibration roles")
            training = fold["training_rows"]
            ids = training + [r["row"] for r in fold["evaluation"]]
            held_ids.extend(r["row"] for r in fold["evaluation"])
            checks = []
            for name in names:
                rows = fold["calibration"][name]["observations"]
                ids += [r["row"] for r in rows]
                checks.append(verify_programme(rows, k, trial["calibration"][name]))
                checked["calibration_rows"] += len(rows)
                checked["calibration_runout_assignments"] += sum(not r["event"] for r in rows)
                checked["programme_certificates"] += 1
            need(len(ids) == len(set(ids)), "disjoint train, calibration and evaluation records")
            exact = [x[0] for x in checks if x[0] is not None]
            ranges = [x[1] for x in checks if x[1] is not None]
            old = max(exact) if len(exact) == 2 else None
            new = (max(x[0] for x in ranges), max(x[1] for x in ranges)) if len(ranges) == 2 else None
            actual = trial["expansion_range_squared"]
            need((None if actual is None else tuple(map(Q, actual))) == new and
                 decode(trial["failure_only_expansion_squared"]) == old == decode(old_trial["factors_squared"][0]),
                 "both programme certificates determine the exact fold bounds")
            summary["programme_folds"] += 1
            summary["failure_only_supported_folds"] += old is not None
            summary["survival_supported_folds"] += new is not None
            summary["uncertain_expansion_folds"] += new is not None and new[0] != new[1]
            checked["programme_folds"] += 1
            for row, output, previous in zip(fold["evaluation"], trial["evaluation"], old_trial["evaluation"],
                                             strict=True):
                need(row["row"] == output["row"] == previous["row"], "preserved evaluation identity")
                anchor = decode(row["anchors"][0][0])
                prior = decode(previous["life_bounds_squared"][0])
                seen = Q(row["cycles"]) ** 2
                need(decode(output["failure_only_lower_squared_cycles"]) == prior,
                     "same previous lower endpoint")
                old_status = "unavailable"
                if prior is not None:
                    old_status = ("observed_reaches_every_lower_endpoint" if prior <= seen else
                                  "below_every_lower_endpoint" if row["event"] else "unresolved_runout")
                need(output["failure_only_status"] == old_status, "correct baseline endpoint classification")
                span = output["lower_endpoint_range_squared_cycles"]
                if anchor is None or new is None:
                    need(prior is None and span is None, "missing support remains unavailable")
                    status = "missing_lower_anchor" if anchor is None else "missing_calibration_programme"
                else:
                    low, high = map(Q, span)
                    need(low * k * new[1] == high * k * new[0] == anchor ** 2,
                         "sharp held-out lower endpoints match the expansion certificates")
                    status = "observed_reaches_every_lower_endpoint"
                    if seen < high:
                        status = "unresolved_runout"
                        if row["event"]:
                            status = "below_every_lower_endpoint" if seen < low else "depends_on_calibration_lives"
                need(output["status"] == status, "literal held-out censoring classification")
                kind = "failures" if row["event"] else "runouts"
                checked[kind] += 1
                summary[f"{kind}_total"] += 1
                summary[f"{kind}_{status}"] += 1
                if prior is None:
                    summary[f"{kind}_newly_supported"] += span is not None
                else:
                    need(Q(span[1]) == prior, "adding runouts preserves the optimistic paired endpoint")
                    summary[f"{kind}_paired"] += 1
                    summary[f"{kind}_reduced_conservative_endpoint"] += Q(span[0]) < prior
        need(len(held_ids) == len(set(held_ids)), "evaluation covers each specimen only once within its material")
        need(result["summary"][material] == dict(summary), "all material summary counts match")
    need(checked == Counter(programme_folds=23, programme_certificates=46, calibration_rows=600,
                            calibration_runout_assignments=28, failures=286, runouts=14),
         "complete retained experiment counts")
    return {"status": "PASS", "counts": dict(checked)}


def audit_controls(source, baseline, result, marker):
    supported = next((m, p, k) for m, groups in result["folds"].items() for p, fold in groups.items()
                     for k, record in fold["calibration"].items() if record["expansion_range_squared"] is not None)
    m, p, k = supported
    rejected = []
    for control in ("inflated_expansion", "fabricated_failure", "forged_verdict"):
        forged = deepcopy(result)
        fold = forged["folds"][m][p]
        row = fold["calibration"][k]
        if control == "inflated_expansion":
            row["expansion_range_squared"][1] = str(Q(row["expansion_range_squared"][1]) + 1)
        elif control == "fabricated_failure":
            row["supported_failures"] += 1
        else:
            fold["evaluation"][0]["status"] = "fabricated_verdict"
        try:
            audit(source, baseline, forged, marker)
        except ValueError:
            rejected.append(control)
    need(len(rejected) == 3, "altered numerical and censoring certificates rejected")
    return rejected
