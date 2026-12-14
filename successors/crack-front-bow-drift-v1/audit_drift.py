"""Check every exact cycle bound and attaining corrected history."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

from run_drift import admit, bind, encode, need, recorded_study


def cycle_terms(tag, pivot, intervals, spans, allowance, cap, drift, rate):
    family, ordinal = tag.split(":")
    i = int(ordinal)
    if family in ("box_lower", "box_upper", "intrinsic_lower", "intrinsic_upper"):
        low, high = intervals[i]
        terms = {
            "box_lower": ("ref", ("bias", i), -cap, 0),
            "box_upper": (("bias", i), "ref", -cap, 0),
            "intrinsic_lower": (("bias", i), ("contrast", i), low, 0),
            "intrinsic_upper": (("contrast", i), ("bias", i), -high, 0),
        }
        return terms[family]
    span = spans[i]
    if family == "pivot_rate":
        start, stop = (i + 1, i) if i < pivot else (i, i + 1)
        return ("contrast", start), ("contrast", stop), -span * (rate or 0), span if rate is None else 0
    need((rate is not None or drift is not None) and family in ("drift_forward", "drift_reverse"),
         "permitted certificate edge")
    start, stop = (i, i + 1) if family == "drift_forward" else (i + 1, i)
    return ("bias", start), ("bias", stop), -span * allowance * (drift or 0), span * allowance if rate is not None else 0


def check_pivot(row, pivot, intervals, spans, allowance, cap, drift, rate):
    minimum = Q(row["minimum"]) if row["minimum"] is not None else None
    cycle = [cycle_terms(edge, pivot, intervals, spans, allowance, cap, drift, rate)
             for edge in row["cycle"]]
    if cycle:
        need(len({edge[0] for edge in cycle}) == len(cycle) and
             all(edge[1] == following[0] for edge, following in zip(cycle, cycle[1:] + cycle[:1], strict=True)),
             "simple directed certificate cycle")
        intercept = sum(edge[2] for edge in cycle)
        slope = sum(edge[3] for edge in cycle)
        if minimum is None:
            need(intercept > 0 and slope == 0, "parameter-independent contradiction")
        else:
            need(minimum > 0 and slope > 0 and intercept == minimum * slope, "sharp positive cycle lower bound")
    else:
        need(minimum == 0, "nonnegative parameter lower bound")
    if minimum is None:
        need(set(row) == {"minimum", "cycle"}, "infeasible branch without primal")
        return None
    contrast = list(map(Q, row["contrast_mm2"]))
    bias = list(map(Q, row["bow_contribution_mm2"]))
    need(all(-cap <= b <= cap and lo <= c - b <= hi
             for c, b, (lo, hi) in zip(contrast, bias, intervals, strict=True)), "attainable input intervals")
    rates = [(y - x) / step for (x, y), step in zip(pairwise(contrast), spans, strict=True)]
    rate_cap = minimum if rate is None else rate
    need(all(value <= rate_cap if i < pivot else -value <= rate_cap for i, value in enumerate(rates)),
         "feasible branch rates")
    ordered = max([Q(0)] + [min(earlier, -later)
                           for i, earlier in enumerate(rates) for later in rates[i + 1:]])
    drift_cap = minimum if rate is not None else drift
    if drift_cap is not None:
        need(all(abs(y - x) <= delta * allowance * drift_cap
                 for (x, y), delta in zip(pairwise(bias), spans, strict=True)), "feasible signed bow path")
    need(ordered <= rate_cap, "direct ordered reversal of witness")
    return minimum, ordered


def check_case(row, intervals, spans, allowance, cap, drift=None, rate=None):
    need(len(row["pivots"]) == len(intervals), "every registered pivot")
    verified = [check_pivot(value, pivot, intervals, spans, allowance, cap, drift, rate)
                for pivot, value in enumerate(row["pivots"])]
    options = [(item[0], i) for i, item in enumerate(verified) if item is not None]
    if not options:
        need(row["minimum"] is None and row["attaining_pivot"] is None, "all pivots excluded")
    else:
        value, pivot = min(options)
        need(Q(row["minimum"]) == value and row["attaining_pivot"] == pivot, "global minimum over pivots")
        if rate is None:
            need(verified[pivot][1] == value, "direct global minimum attainment")
    return len(verified), sum(item is not None for item in verified), sum(bool(item["cycle"]) for item in row["pivots"])


def check(plan, parent, previous, result, pin):
    allowance = Q(parent["single_image_contrast_error_mm2_per_mm_bow"])
    cap = allowance * Q(plan["absolute_bow_limit_mm"])
    scale = plan["cycle_scale"]
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin
         and Q(result["single_image_contrast_error_mm2_per_mm_bow"]) == allowance
         and result["cycle_scale"] == scale, "same study and units")
    need(set(result["specimens"]) == set(parent["specimens"]), "complete source cohort")
    cases, pivots, feasible, certificates, parent_checks = 0, 0, 0, 0, 0
    for name, translations in parent["specimens"].items():
        need(set(result["specimens"][name]) == set(translations), "complete transverse shift arms")
        for arm, original in translations.items():
            row = result["specimens"][name][arm]
            cycles = [r["cycle"] for r in original["checkpoints"]]
            need(row["cycles"] == cycles and len(cycles) == 8 and cycles == sorted(set(cycles)), "archived cycle spacing")
            spans = [Q(end - start, scale) for start, end in pairwise(cycles)]
            intervals = [(Q(record["minimum"][0]), Q(record["maximum"][0])) for record in original["checkpoints"]]
            need(set(row["at_drift"]) == set(plan["maximum_drift_mm_per_cycle_scale"])
                 and set(row["inverse"]) == set(plan["inverse_rate_limit_mm2_per_cycle_scale"]),
                 "complete registered drift and rate arms")
            for title, rows in (("at_drift", row["at_drift"]), ("inverse", row["inverse"])):
                for label, data in rows.items():
                    drift = Q(label) if title == "at_drift" and label != "independent" else None
                    rate = Q(label) if title == "inverse" else None
                    n, count, proofs = check_case(data, intervals, spans, allowance, cap, drift=drift, rate=rate)
                    cases += 1
                    pivots += n
                    feasible += count
                    certificates += proofs
            chosen = previous["specimens"][name][arm]["metrics"]["rate"]["witnesses"][plan["absolute_bow_limit_mm"]]
            need(Q(row["at_drift"]["independent"]["minimum"]) == Q(chosen["minimum"]), "exact parent independent bow")
            parent_checks += 1
            for design, solution in row["inverse"].items():
                for d in plan["maximum_drift_mm_per_cycle_scale"][:-1]:
                    drift_needed = solution["minimum"]
                    need((drift_needed is not None and Q(d) >= Q(drift_needed)) ==
                         (Q(row["at_drift"][d]["minimum"]) <= Q(design)), "direct and inverse inequalities agree")
    return {"status": "PASS", "cases": cases, "pivots_checked": pivots,
            "feasible_histories_checked": feasible, "cycle_certificates_checked": certificates,
            "exact_parent_controls": parent_checks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, parent, previous, record = bind()
    marker = admit(plan, record, args.freeze_sha256)
    result = recorded_study(marker, args.study_sha256)
    audit = check(plan, parent, previous, result, args.freeze_sha256)
    print(encode(audit | {"study_sha256": args.study_sha256}).decode(), end="")
