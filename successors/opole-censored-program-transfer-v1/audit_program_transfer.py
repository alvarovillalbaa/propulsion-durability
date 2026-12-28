"""Rebuild programme splits and verify every bound from literal XML rows."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product

from run_program_transfer import need, summaries
from audit import dominates, raw_rows


def literal_programme(stress, zero, plan):
    sm, tm, sa, ta = stress
    sa = abs(sa) if abs(sa) > zero else 0
    total = sa+ta
    tolerance = Q(plan["fraction_assignment_tolerance"])
    r_choices = [r for r in map(Q, plan["nominal_mean_to_amplitude"])
                 if abs(sm+tm-r*total) <= tolerance*total]
    need(len(r_choices) == 1, "unique nominal mean-to-amplitude family")
    stress_ratio = (r_choices[0]-1)/(r_choices[0]+1)
    if not ta:
        mode = "bending"
    elif not sa:
        mode = "torsion"
    else:
        shares = [z for z in map(Q, plan["nominal_combined_shear_fractions"]) if abs(ta-z*total) <= tolerance*total]
        need(len(shares) == 1, "unique nominal combined load ratio")
        mode = "combined_" + str(shares[0]/(1-shares[0]))
    return f"{mode},R={stress_ratio}"


def pair_minimum(rows, order, zero, counts):
    needed = Q(1)
    for (a, n, _), (b, m, event) in product(rows.values(), repeat=2):
        if event and dominates(a, b, order, zero):
            needed = max(needed, n/m)
            counts["within_set_relations_checked"] += 1
    return needed


def check_fit(rows, saved, order, zero, counts):
    k = pair_minimum(rows, order, zero, counts)
    need(saved["records"] == len(rows) and saved["runouts"] == sum(row[2] == 0 for row in rows.values())
         and Q(saved["factor_squared"]) == k, "literal training factor and support")
    pair = saved["forcing_pair"]
    if k > 1:
        i, j = pair
        upper_load, n, _ = rows[i]
        lower_load, m, event = rows[j]
        need(event and dominates(upper_load, lower_load, order, zero) and n == k*m, "training limiting pair literal equality")
    else:
        need(pair is None, "unit discrepancy has no violating pair")
    return k


def bound_value(row, saved, candidates, lower):
    extreme = (max if lower else min)(candidates.values(), default=None)
    if extreme is None:
        need(saved is None, "missing load comparisons leave one side open")
        return None
    anchor, token = saved
    need(anchor in candidates and Q(token) == candidates[anchor] == extreme,
         f"worksheet anchor attains its exact directional bound for row {row}")
    return extreme


def check_arm(train, withheld, order, zero, k, inside, saved, counts):
    need(Q(saved["factor_squared"]) == k, "same train-only factor")
    outcomes = saved["heldouts"]
    need([r["row"] for r in outcomes] == list(withheld), "preserve all held-out worksheet addresses")
    requirement = inside
    for i, record in zip(withheld, outcomes, strict=True):
        point, cycles, event = withheld[i]
        need(record["event"] == event and Q(record["cycles"]) == cycles, "literal event or censoring cycle")
        lower_candidates, upper_candidates = {}, {}
        for j, (stress, life, failed) in train.items():
            if dominates(stress, point, order, zero):
                lower_candidates[j] = life
                if event:
                    requirement = max(requirement, life**2/(cycles**2*k))
                    counts["between_set_relations_checked"] += 1
            if failed and dominates(point, stress, order, zero):
                upper_candidates[j] = life
                requirement = max(requirement, cycles**2/(life**2*k))
                counts["between_set_relations_checked"] += 1
        a = bound_value(i, record["lower_anchor"], lower_candidates, True)
        b = bound_value(i, record["upper_anchor"], upper_candidates, False)
        if a is not None and b is not None:
            need(a <= k*b, "training boxes leave a nonempty two-sided interval")
            bounds = "two_sided"
        elif a is not None:
            bounds = "lower_only"
        else:
            bounds = "upper_only" if b is not None else "unbounded"
        relation = "contained" if event else "stop_compatible"
        if b is not None and (cycles/b)**2 > k:
            relation = "above_upper"
        if event and a is not None and (a/cycles)**2 > k:
            relation = "below_lower"
        can_insert = (not event or a is None or a <= cycles*k) and (b is None or cycles <= b*k)
        need(record["raw_status"] == relation and record["support"] == bounds
             and record["compatible_at_training_factor"] == can_insert, "exact held-out direction and box overlap")
        counts["withheld_test_roles_checked"] += 1
    need(Q(saved["heldout_joint_factor_squared"]) == requirement
         and saved["joint_compatible_at_training_factor"] == (requirement <= k),
         "pairwise box feasibility implies the recorded sharp joint widening")
    counts["joint_programme_bounds_checked"] += 1


def small_box_controls():
    checked = 0
    boxes = tuple((a, b) for a in range(1, 4) for b in range(a, 4))
    for intervals in product(boxes, repeat=4):
        ordered = ((0, 1), (0, 2), (0, 3), (1, 3), (2, 3))
        pairwise_ok = all(intervals[i][0] <= intervals[j][1] for i, j in ordered)
        feasible = any(all(chosen[i] <= chosen[j] for i, j in ordered)
                       for chosen in product(*(range(a, b+1) for a, b in intervals)))
        need(feasible == pairwise_ok, "explicit non-total-order box enumeration")
        checked += 1
    return checked


def audit(plan, earlier, source, baseline, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()), "original programme transfer study")
    sheets = raw_rows(source)
    zero = Q(earlier["axial_zero_band_MPa"])
    counts = Counter()
    need(sheets.keys() == saved["folds"].keys() == earlier["sheets"].keys(), "both measured materials")
    for material, rows in sheets.items():
        expected = earlier["sheets"][material]
        need(len(rows) == expected["records"] and sum(v[2] == 0 for v in rows.values()) == expected["runouts"],
             "all literal runouts and events retained")
        counts["source_rows_checked"] += len(rows)
        counts["source_runouts_checked"] += expected["runouts"]
        groups = defaultdict(dict)
        for i, v in rows.items():
            groups[literal_programme(v[0], zero, plan)][i] = v
        reported = saved["folds"][material]
        need(groups.keys() == reported.keys() and len(groups) == plan["expected_families"][material], "same independent programme assignment")
        for o in plan["orders"]:
            previous, = [r for r in baseline["outcomes"] if r["rule"] == o and r["material"] == material
                         and r["cohort"] == "all" and r["near_zero"] == "snap"]
            need(pair_minimum(rows, o, zero, counts) == Q(previous["factor_squared"]), "literal full-cohort parity")
        for family, withheld in groups.items():
            train = {i: row for i, row in rows.items() if i not in withheld}
            events = {i: row for i, row in train.items() if row[2]}
            need(reported[family].keys() == set(plan["orders"]), "both registered order models")
            for order, role in reported[family].items():
                k = check_fit(train, role["training_minima"]["with_runouts"], order, zero, counts)
                e = check_fit(events, role["training_minima"]["events_only"], order, zero, counts)
                inside = pair_minimum(withheld, order, zero, counts)
                need(Q(role["within_holdout_factor_squared"]) == inside and role["arms"].keys() == set(plan["training_arms"]),
                     "independent held-out-only lower limit and training arms")
                for arm, cohort, factor in zip(plan["training_arms"], (train, events, events), (k, k, e), strict=True):
                    check_arm(cohort, withheld, order, zero, factor, inside, role["arms"][arm], counts)
            counts["programmes_checked"] += 1
    need(saved["summary"] == summaries(saved["folds"], plan["training_arms"])
         and counts["withheld_test_roles_checked"] == 1800, "complete comparative summaries")
    counts["small_exhaustive_controls"] = small_box_controls()
    return {"status": "PASS", **counts}
