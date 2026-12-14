"""Rebuild all calibration inputs, exact fits and per-specimen assignment counts."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations
import json
from math import comb

from audit_programme_calibration import check_fit, decode, dominance_region, literal_point, literal_programme, raw_rows
from run_assignment import card_digest, material_summary, need


def literal_bounds(groups, train, points):
    results = {}
    for i, (_, life, event) in groups.items():
        p, q = points[i]
        low = max((value for j, (_, value, _) in train.items() if points[j][0] >= p and points[j][1] >= q), default=None)
        high = min((value for j, (_, value, failed) in train.items() if failed and points[j][0] <= p and points[j][1] <= q), default=None)
        results[i] = (Q(life), bool(event), low, high)
    return results


def literal_factors(rows, k):
    first = max((Q(max(n*n*k, lo*lo), n*n*k)
                 for n, event, lo, _ in rows.values() if event and lo is not None), default=None)
    second = max((Q(max(hi*hi*k, n*n), hi*hi*k)
                  for n, event, _, hi in rows.values() if event and hi is not None), default=None)
    return first, second


def observe(row, event, life, pair, counts, endpoints):
    l, u = pair
    counts["assignments"] += 1
    counts["lower_available"] += l is not None
    counts["upper_available"] += u is not None
    both = l is not None and u is not None
    counts["two_sided"] += both
    x = life**2
    observed_below = l is not None and x < l
    observed_above = u is not None and x > u
    if event:
        counts["below_lower"] += observed_below
        counts["above_upper"] += observed_above
        counts["contained"] += both and not (observed_above or observed_below)
        counts["two_sided_excluded"] += both and (observed_above or observed_below)
    else:
        counts["observed_reaches_lower"] += l is not None and not observed_below
        counts["observed_exceeds_upper"] += observed_above
    for direction, value in enumerate(pair):
        if value is not None:
            endpoints[row][direction].append(value)


def normalized(data):
    return json.loads(json.dumps(data, default=str))


def audit(plan, params, original, source, reference, archived, directional, saved, marker):
    need(all(saved[key] == value for key, value in marker.items()), "same frozen assignment result")
    roster = raw_rows(source)
    need(roster.keys() == saved["materials"].keys() == plan["expected_programmes"].keys(), "complete material identity")
    zero = Q(original["axial_zero_band_MPa"])
    total = Counter()
    for material, rows in roster.items():
        groups = defaultdict(dict)
        for i, entry in rows.items():
            groups[literal_programme(entry[0], zero, params)][i] = entry
        names = sorted(groups)
        details = saved["materials"][material]
        need(len(names) == plan["expected_programmes"][material] == details["programme_count"], "complete programme population")
        spans = {}
        for i, (a, _, _) in rows.items():
            for j, (b, _, _) in rows.items():
                rectangle = dominance_region(a, b, zero)
                if rectangle is not None:
                    spans[i, j] = rectangle
        expected_counts = {i: Counter() for i in rows}
        endpoints = {i: ([], []) for i in rows}
        cyclic_count = fits = 0
        for excluded, fit in zip(combinations(names, 3), details["fits"], strict=True):
            need(list(excluded) == fit["omitted"] and fit["roles"].keys() == set(excluded)
                 and fit["calibration_scores_squared"].keys() == set(excluded), "complete triple and three permutations")
            reserved = {i for key in excluded for i in groups[key]}
            train = {i: entry for i, entry in rows.items() if i not in reserved}
            weights, k = check_fit(train, spans, zero, reference, fit)
            fits += 1
            points = {i: literal_point(entry[0], zero, weights) for i, entry in rows.items()}
            held = {key: literal_bounds(groups[key], train, points) for key in excluded}
            scores = {key: literal_factors(held[key], k) for key in excluded}
            need(normalized(scores) == fit["calibration_scores_squared"], "separate maxima of exact failure scores")
            for target, role in fit["roles"].items():
                calibration = set(excluded) - {target}
                factors = []
                for d in (0, 1):
                    available = [scores[key][d] for key in calibration if scores[key][d] is not None]
                    factors.append(max(available) if len(available) == 2 else None)
                need(factors == [decode(v) for v in role["factors_squared"]], "both calibration groups support the applied endpoint")
                cards = []
                for i, (life, event, anchor_l, anchor_u) in sorted(held[target].items()):
                    l = None if anchor_l is None or factors[0] is None else Q(anchor_l*anchor_l, k*factors[0])
                    u = None if anchor_u is None or factors[1] is None else Q(anchor_u*anchor_u)*k*factors[1]
                    need(l is None or u is None or l <= u, "literal fatigue interval order")
                    cards.append([i, event, life, l, u])
                    observe(i, event, life, (l, u), expected_counts[i], endpoints)
                need(card_digest(cards) == role["row_cards_sha256"], "all literal held-out endpoint cards reproduce")
                total["held_out_assignments"] += len(cards)
                prior = archived["folds"][material][target]
                if calibration == set(prior["calibration_programmes"]):
                    base = directional["folds"][material][target]["endpoint_inclusive"]
                    need(k == Q(prior["factor_squared"]) and weights == tuple(map(Q, prior["weights"]))
                         and sorted(train) == prior["training_rows"]
                         and factors == [decode(v) for v in base["factors_squared"]],
                         "the cyclic parent fit and calibration are reproduced")
                    origin = {a["row"]: [decode(v) for v in a["life_bounds_squared"]] for a in base["evaluation"]}
                    need({i: [l, u] for i, _, _, l, u in cards} == origin, "retained endpoints at their original roles")
                    cyclic_count += 1
        need(fits == details["fit_count"] == comb(len(names), 3) and details["roles"] == 3*fits
             and cyclic_count == details["cyclic_checks"] == len(names), "complete fit, role and original-assignment census")
        summary = {}
        for key in names:
            for row, (_, life, event) in groups[key].items():
                c = expected_counts[row]
                need(c["assignments"] == comb(len(names)-1, 2), "every pair evaluated on every specimen")
                a, b = ([min(tab), max(tab)] if tab else [] for tab in endpoints[row])
                summary[row] = {"programme": key, "event": bool(event), "observed_cycles": life,
                                "counts": c, "lower_squared_range": a, "upper_squared_range": b}
        need(normalized(summary) == details["by_specimen"], "all specimen frequencies and endpoint ranges agree")
        need(material_summary(summary) == details["summary"], "same summary of independent results")
        total["source_rows"] += len(rows)
        total["source_runouts"] += sum(not row[2] for row in rows.values())
        total["exact_training_fits"] += fits
        total["role_assignments"] += 3*fits
        total["original_assignments_recovered"] += cyclic_count
    need(total["source_rows"] == 300 and total["source_runouts"] == 14
         and total["exact_training_fits"] == plan["expected_training_fits"]
         and total["role_assignments"] == plan["expected_role_assignments"], "complete external-source audit")
    return {"status": "PASS", "counts": dict(total)}
