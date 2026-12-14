"""Independently validate exclusion covers and zero-reversal witnesses."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

from run_threshold import CURVATURE, admit, bind, encode, need, recorded
from audit_span import FrontIntegral, SOURCE_AUDIT, witness_rate
from audit_drift import cycle_terms


def exclusion(endpoint, fronts, radius, residual, spans, coefficient, cap, drift):
    cursor = -radius
    verified = 0
    cells = endpoint["cover"]
    need(len(cells) == endpoint["center_splits"] + 1, "complete exclusion bisection")
    for leaf in cells:
        left, right = map(Q, leaf["center_domain_mm"])
        need(cursor == left < right <= radius, "complete gap-free threshold cover")
        cursor = right
        ranges = [front.domain_values(max(-radius, left - residual), min(radius, right + residual))
                  for front in fronts]
        need(len(leaf["pivot_cycles"]) == len(fronts), "excluded valley pivots")
        for pivot, tags in enumerate(leaf["pivot_cycles"]):
            cycle = [cycle_terms(t, pivot, ranges, spans, coefficient, cap, drift, None) for t in tags]
            need(bool(cycle) and len({x[0] for x in cycle}) == len(cycle)
                 and all(a[1] == b[0] for a, b in zip(cycle, cycle[1:] + cycle[:1], strict=True)),
                 "directed simple threshold cycle")
            need(sum(row[2] for row in cycle) > 0, "a strictly positive cycle at zero rate")
            verified += 1
    need(cursor == radius, "full center domain ruled out")
    return len(cells), verified


def check_bracket(card, ceiling, tolerance, settings, fronts, radius, spans, coefficient, bow, parameters):
    lo, hi = (Q(card[k]) for k in ("lower", "upper"))
    need(0 <= lo <= hi <= ceiling, "radius or drift bounds within search")
    upper = card["upper_endpoint"]
    lower = card["lower_endpoint"]
    need(upper["status"] == "feasible"
         and 0 <= upper["center_splits"] <= settings["maximum_center_splits_per_probe"], "upper endpoint witness")
    drift, residual = parameters(hi)
    need(witness_rate(upper["witness"], fronts, radius, residual, spans, coefficient, bow, drift) == 0,
         "upper endpoint attains zero ordered rate")
    if lower["status"] == "excluded":
        need(lo < hi and 0 <= lower["center_splits"] <= settings["maximum_center_splits_per_probe"],
             "distinct and certified lower endpoint")
        drift, residual = parameters(lo)
        cells, pivots = exclusion(lower, fronts, radius, residual, spans, coefficient, bow, drift)
    else:
        need(lower["status"] == "domain_floor" and lo == 0, "zero is the unconditional domain floor")
        if hi:
            need(lower["zero_probe"]["status"] == "indeterminate"
                 and lower["zero_probe"]["center_splits"] == settings["maximum_center_splits_per_probe"],
                 "bounded failure to classify zero")
        cells, pivots = 0, 0
    need(card["within_tolerance"] == (hi - lo <= tolerance)
         and 1 <= card["probe_count"] <= 2 + 3 * settings["maximum_parameter_iterations"], "registered width and budget")
    return lo, hi, cells, pivots


def audit(plan, scope, cplan, settings, geometry, prior, result, pin):
    radius = Q(scope["absolute_transverse_radius_mm"])
    tolerance = Q(plan["absolute_inverse_width"])
    name = plan["primary_specimen"]
    edges = tuple(map(Q, cplan["band_edges_mm"]))
    coefficient = (edges[-1] - edges[0]) / 4
    cap = coefficient * Q(settings["absolute_bow_limit_mm"])
    scale = settings["cycle_scale"]
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin
         and result["specimen"] == name and result["cycle_scale"] == scale
         and coefficient == Q(geometry["single_image_contrast_error_mm2_per_mm_bow"]),
         "same model and units")
    _, roster = CURVATURE.source_profiles(cplan)
    records = roster[name]
    dates = sorted(records)
    need(dates == result["cycles"] == prior["specimens"][name]["cycles"], "matched archived dates")
    steps = [Q(b - a, scale) for a, b in pairwise(dates)]
    rows = [SOURCE_AUDIT.read_coordinates(records[c], name == "DEM_02") for c in dates]
    fronts = [FrontIntegral(x, y, edges, radius) for x, y in rows]
    parent_witness = prior["specimens"][name]["arms"]["independent"]["0"]["witness"]
    drift_bound = max(abs(b - a) / (coefficient * step)
                      for (a, b), step in zip(pairwise(map(Q, parent_witness["bow_contribution_mm2"])),
                                             steps, strict=True))
    need(drift_bound == Q(result["upper_axial_search_bound_from_prior_witness"])
         and witness_rate(parent_witness, fronts, radius, Q(0), steps, coefficient, cap, drift_bound) == 0,
         "finite axial search ceiling is feasible")
    lateral = result["lateral_residual_given_axial_drift"]
    labels = plan["axial_drift_slices_mm_per_100000_cycles"]
    need(set(lateral) == set(labels), "full frozen drift slices")
    lateral_ceiling = Q(plan["lateral_upper_bracket_mm"])
    need(witness_rate(prior["specimens"][name]["arms"]["0"][str(lateral_ceiling)]["witness"], fronts,
                      radius, lateral_ceiling, steps, coefficient, cap, Q(0)) == 0,
         "inherited upper radius feasible with shared bow")
    counts = []
    for label in labels:
        drift = None if label == "independent" else Q(label)
        counts.append(check_bracket(lateral[label], lateral_ceiling, tolerance, plan, fronts,
                                    radius, steps, coefficient, cap, lambda w: (drift, w)))
    need(all(next_lower <= prior_upper for (_, prior_upper, _, _), (next_lower, _, _, _) in pairwise(counts)),
         "radius thresholds obey nested drift support")
    axial = result["axial_drift_given_shared_lateral_shift"]
    d_min, d_max, cells, pivots = check_bracket(axial, drift_bound, tolerance, plan, fronts,
                                              radius, steps, coefficient, cap, lambda d: (d, Q(0)))
    for label, (lo, hi, _, _) in zip(labels, counts, strict=True):
        if label == "independent" or Q(label) >= d_max:
            need(lo == hi == 0, "shared-shift parity above the axial threshold")
        elif Q(label) <= d_min and axial["lower_endpoint"]["status"] == "excluded":
            need(hi > 0 and lateral[label]["lower_endpoint"]["status"] == "excluded", "shared-shift parity below axial threshold")
    counts.append((d_min, d_max, cells, pivots))
    controls = result["full_support_control_positive_rate_lower_bounds"]
    need(set(controls) == set(plan["positive_full_support_controls"]), "both 40 N m controls")
    for label, value in controls.items():
        card = prior["specimens"][label]["arms"]["independent"][str(radius)]
        need(Q(value) == Q(card["lower"]) > 0, "positive lower bound under widest modeled support")
    return {"status": "PASS", "archived_profiles": len(rows), "independent_coordinate_rows": sum(len(x) for x, _ in rows),
            "checked_inverse_brackets": len(counts), "within_tolerance": sum(hi - lo <= tolerance for lo, hi, _, _ in counts),
            "complete_exclusion_covers": sum(n > 0 for _, _, n, _ in counts), "cover_cells": sum(n for _, _, n, _ in counts),
            "strict_positive_cycles": sum(n for _, _, _, n in counts), "exact_zero_thresholds": sum(hi == 0 for _, hi, _, _ in counts),
            "full_support_controls": len(controls)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, scope, cplan, settings, geometry, prior, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    report = audit(plan, scope, cplan, settings, geometry, prior, result, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
