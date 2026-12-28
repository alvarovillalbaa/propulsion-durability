"""Reconstruct covered polygons and verify every certified drift bound."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise, product

from run_affine import CURVATURE, admit, bind, encode, need, recorded
from audit_threshold import FrontIntegral, SOURCE_AUDIT, cycle_terms


def polygons(root, path, radius):
    left, right, bottom, top = root
    for side in path:
        if right - left >= top - bottom:
            mid = (left + right) / 2
            left, right = (left, mid) if side == "0" else (mid, right)
        else:
            mid = (bottom + top) / 2
            bottom, top = (bottom, mid) if side == "0" else (mid, top)
    vertices = set(product((left, right), (bottom, top)))
    vertices.update((x, radius - x) for x in (left, right) if bottom <= radius - x <= top)
    vertices.update((radius - y, y) for y in (bottom, top) if left <= radius - y <= right)
    return [(x, y) for x, y in vertices if x + y <= radius]


def verify_cover(cover, root, fronts, fractions, steps, coefficient, cap, splits):
    radius = root[1]
    paths = sorted(cover)
    need(len(paths) == splits + 1 and all(set(p) <= {"0", "1"} and len(p) <= splits for p in paths)
         and all(not b.startswith(a) for a, b in pairwise(paths))
         and sum(Q(1, 2 ** len(path)) for path in paths) == 1, "complete rectangle partition")
    lower_bounds, verified = [], 0
    for path in paths:
        vertices = polygons(root, path, radius)
        leaf = cover[path]
        if not vertices:
            need(leaf["status"] == "outside" and leaf["lower"] is None, "empty clipped cell")
            continue
        intervals = []
        for front, t in zip(fronts, fractions, strict=True):
            shifts = [x + y * t for x, y in vertices]
            intervals.append(front.domain_values(min(shifts), max(shifts)))
        need(leaf["status"] == "bounded" and len(leaf["pivots"]) == len(fronts), "every valley pivot in clipped cell")
        minima = []
        for pivot, card in enumerate(leaf["pivots"]):
            value = None if card["minimum"] is None else Q(card["minimum"])
            tags = card["cycle"]
            if tags:
                need(all(tag.split(":")[1].isdigit() for tag in tags), "nonnegative cycle indices")
                cycle = [cycle_terms(tag, pivot, intervals, steps, coefficient, cap, None, Q(0)) for tag in tags]
                need(len({row[0] for row in cycle}) == len(cycle)
                     and all(a[1] == b[0] for a, b in zip(cycle, cycle[1:] + cycle[:1], strict=True)),
                     "simple directed affine cycle")
                intercept, slope = (sum(r[i] for r in cycle) for i in (2, 3))
                if value is None:
                    need(slope == 0 and intercept > 0, "excluded at every drift")
                else:
                    need(value > 0 and slope > 0 and intercept == slope * value, "proved positive axial floor")
                verified += 1
            else:
                need(value == 0, "zero unconditional axial floor")
            if value is not None:
                minima.append(value)
        leaf_lower = min(minima, default=None)
        need(leaf["lower"] == (None if leaf_lower is None else str(leaf_lower)), "local floor across pivots")
        if leaf_lower is not None:
            lower_bounds.append(leaf_lower)
    return min(lower_bounds), verified


def verify_witness(card, root, fronts, fractions, steps, coefficient, cap):
    offset, travel = map(Q, card["offset_travel_mm"])
    need(root[0] <= offset <= root[1] and root[2] <= travel <= root[3] and offset + travel <= root[1],
         "one common affine path within travel support")
    bow = list(map(Q, card["bow_contribution_mm2"]))
    contrast = list(map(Q, card["corrected_contrast_mm2"]))
    drift = Q(card["drift"])
    for f, t, bias, value in zip(fronts, fractions, bow, contrast, strict=True):
        need(f.value(offset + travel * t) + bias == value and abs(bias) <= cap, "literal contrast at one affine path")
    need(max(abs(b - a) / (coefficient * step) for (a, b), step in zip(pairwise(bow), steps, strict=True)) == drift,
         "realized axial drift in the model units")
    pivot = card["pivot"]
    need(0 <= pivot < len(fronts) and all(b <= a if i < pivot else a <= b for i, (a, b) in enumerate(pairwise(contrast))),
         "witness has no ordered reversal")
    return drift


def audit(plan, scope, cplan, settings, geometry, prior, study, pin):
    edges = tuple(map(Q, cplan["band_edges_mm"]))
    coefficient = (edges[-1] - edges[0]) / 4
    cap = coefficient * Q(settings["absolute_bow_limit_mm"])
    scale = settings["cycle_scale"]
    radius = Q(scope["absolute_transverse_radius_mm"])
    name = plan["specimen"]
    _, roster = CURVATURE.source_profiles(cplan)
    records = roster[name]
    dates = sorted(records)
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin and study["specimen"] == name
         and study["cycle_scale"] == scale and study["cycles"] == dates == prior["cycles"]
         and coefficient == Q(geometry["single_image_contrast_error_mm2_per_mm_bow"]), "matched units and archive")
    steps = [Q(b - a, scale) for a, b in pairwise(dates)]
    raw = [SOURCE_AUDIT.read_coordinates(records[c], name == "DEM_02") for c in dates]
    fronts = [FrontIntegral(x, y, edges, radius) for x, y in raw]
    duration = dates[-1] - dates[0]
    directions = {"increasing": [Q(c - dates[0], duration) for c in dates],
                  "decreasing": [Q(dates[-1] - c, duration) for c in dates]}
    shared = prior["axial_drift_given_shared_lateral_shift"]
    need(study["shared_shift_drift_bracket"] == [shared["lower"], shared["upper"]]
         and study["full_support_control_positive_rate_lower_bounds"] == prior["full_support_control_positive_rate_lower_bounds"]
         and all(Q(x) > 0 for x in study["full_support_control_positive_rate_lower_bounds"].values()), "inherited controls")
    need(set(study["caps"]) == set(plan["total_lateral_travel_caps_mm"]), "complete travel cap design")
    tolerance = Q(plan["target_axial_drift_width_mm_per_100000_cycles"])
    cells = cycles = converged = 0
    bounds = {}
    for label in plan["total_lateral_travel_caps_mm"]:
        by_direction = study["caps"][label]
        need(set(by_direction) == set(directions) == set(plan["directions"]), "complete signed travel")
        bounds[label] = {}
        root = (-radius, radius, Q(0), Q(label))
        for direction, card in by_direction.items():
            lo, hi = map(Q, (card["lower"], card["upper"]))
            splits = card["splits"]
            need(type(splits) is int and 0 <= splits <= plan["maximum_rectangle_splits_per_arm"], "registered split budget")
            minimum, checked = verify_cover(card["cover"], root, fronts, directions[direction], steps, coefficient, cap, splits)
            drift = verify_witness(card["witness"], root, fronts, directions[direction], steps, coefficient, cap)
            met = hi - lo <= tolerance
            need(0 <= lo == minimum <= hi == drift <= Q(shared["upper"]) and card["within_tolerance"] is met
                 and (met or splits == plan["maximum_rectangle_splits_per_arm"]), "certified global bounds and stop rule")
            cells += len(card["cover"])
            cycles += checked
            converged += met
            bounds[label][direction] = [lo, hi]
    for label, larger in pairwise(plan["total_lateral_travel_caps_mm"]):
        need(Q(label) < Q(larger) and all(bounds[larger][d][0] <= bounds[label][d][1] for d in directions),
             "nested domains cannot increase the minimum")
    return {"status": "PASS", "archived_profiles": len(fronts), "independent_coordinate_rows": sum(len(x) for x, _ in raw),
            "cover_cells": cells, "checked_cycles": cycles, "within_tolerance": converged, "certified_brackets": bounds}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, scope, cplan, settings, geometry, prior, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    report = audit(plan, scope, cplan, settings, geometry, prior, study, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
