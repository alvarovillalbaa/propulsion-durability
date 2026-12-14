"""Independently integrate fronts and verify common-center rate enclosures."""

import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from itertools import pairwise

from run_span import CURVATURE, OWNER, admit, bind, encode, need, recorded
from audit_drift import cycle_terms


SOURCE_AUDIT = CURVATURE.existing_module(
    (CURVATURE.HERE / "audit.py").relative_to(OWNER), "span_independent_front_integrals"
)


class FrontIntegral:
    def __init__(self, positions, heights, edges, radius):
        self.value = SOURCE_AUDIT.exact_contrast(positions, heights, edges)
        knots = sorted({-radius, radius, *(y - x for y in positions for x in edges if abs(y - x) < radius)})
        marks = set(knots)
        endpoints = [self.value(x) for x in knots]
        for (left, right), (f0, f1) in zip(pairwise(knots), pairwise(endpoints), strict=True):
            a = 2 * (f0 + f1 - 2 * self.value((left + right) / 2))
            if a:
                local = (a + f0 - f1) / (2 * a)
                if 0 < local < 1:
                    marks.add(left + (right - left) * local)
        self.grid = sorted(marks)
        self.samples = [self.value(s) for s in self.grid]

    def domain_values(self, left, right):
        i, j = bisect_left(self.grid, left), bisect_right(self.grid, right)
        values = self.samples[i:j] + [self.value(left), self.value(right)]
        return min(values), max(values)


def cover_bound(cover, fronts, radius, residual, spans, allowance, bow_cap, drift):
    cursor = -radius
    minima = []
    checked = 0
    for cell in cover:
        left, right = map(Q, cell["center_domain_mm"])
        need(cursor == left < right <= radius, "complete gap-free center cover")
        cursor = right
        reported = Q(cell["lower"])
        need(reported >= 0, "nonnegative rate bound")
        minima.append(reported)
        if reported == 0:
            need(cell["pivot_cycles"] == [], "nonnegative leaf needs no cycles")
            continue
        intervals = [f.domain_values(max(-radius, left - residual), min(radius, right + residual)) for f in fronts]
        need(len(cell["pivot_cycles"]) == len(fronts), "each covered pivot has a cycle")
        thresholds = []
        for pivot, tags in enumerate(cell["pivot_cycles"]):
            cycle = [cycle_terms(tag, pivot, intervals, spans, allowance, bow_cap, drift, None) for tag in tags]
            need(bool(cycle) and len({x[0] for x in cycle}) == len(cycle)
                 and all(a[1] == b[0] for a, b in zip(cycle, cycle[1:] + cycle[:1], strict=True)),
                 "valid simple lower-bound cycle")
            coefficient = sum(edge[3] for edge in cycle)
            need(coefficient > 0, "positive rate coefficient")
            thresholds.append(sum(edge[2] for edge in cycle) / coefficient)
            checked += 1
        need(reported == min(thresholds), "certified leaf rate lower bound")
    need(cursor == radius and bool(minima), "full transverse domain")
    return min(minima), checked


def witness_rate(witness, fronts, radius, residual, spans, allowance, cap, drift):
    center = Q(witness["center_mm"])
    need(-radius <= center <= radius, "feasible common center")
    contrast = list(map(Q, witness["corrected_contrast_mm2"]))
    bow = list(map(Q, witness["bow_contribution_mm2"]))
    for f, bracket, c, error in zip(fronts, witness["shift_brackets_mm"], contrast, bow, strict=True):
        left, right = map(Q, bracket)
        bare = c - error
        need(max(-radius, center - residual) <= left <= right <= min(radius, center + residual)
             and (f.value(left) - bare) * (f.value(right) - bare) <= 0 and abs(error) <= cap,
             "common-center shift and signed bow witness")
    if drift is not None:
        need(all(abs(b - a) <= allowance * drift * step
                 for (a, b), step in zip(pairwise(bow), spans, strict=True)), "chronological bow bound")
    changes = [(b - a) / step for (a, b), step in zip(pairwise(contrast), spans, strict=True)]
    direct = max(Q(0), *(min(up, -down) for i, up in enumerate(changes) for down in changes[i + 1:]))
    pivot = witness["pivot"]
    need(0 <= pivot < len(fronts) and all((v if i < pivot else -v) <= direct for i, v in enumerate(changes))
         and Q(witness["rate"]) == direct, "direct ordered witness and pivot")
    return direct


def audit(plan, cplan, settings, curvature, parent, outcome, pin):
    radius = Q(plan["absolute_transverse_radius_mm"])
    tolerance = Q(plan["target_rate_enclosure_mm2_per_100000_cycles"])
    scale = settings["cycle_scale"]
    edges = tuple(map(Q, cplan["band_edges_mm"]))
    allowance = (edges[-1] - edges[0]) / 4
    cap = allowance * Q(settings["absolute_bow_limit_mm"])
    need(outcome["study"] == plan["study"] and outcome["freeze_sha256"] == pin
         and outcome["cycle_scale"] == scale and allowance == Q(outcome["one_image_bow_contrast_mm2_per_mm"])
         == Q(curvature["single_image_contrast_error_mm2_per_mm_bow"]), "frozen units and outcome")
    _, roster = CURVATURE.source_profiles(cplan)
    need(set(outcome["specimens"]) == set(roster), "complete fatigue cohort")
    drift_labels = plan["axial_bow_drift_mm_per_100000_cycles"]
    radii = plan["residual_transverse_radius_mm"]
    cases = cells = cycles_checked = converged = rows = 0
    for name, records in roster.items():
        specimen = outcome["specimens"][name]
        cycles = sorted(records)
        need(specimen["cycles"] == cycles and set(specimen["arms"]) == set(drift_labels), "same image dates and drift arms")
        spans = [Q(b - a, scale) for a, b in pairwise(cycles)]
        raw = [SOURCE_AUDIT.read_coordinates(records[c], name == "DEM_02") for c in cycles]
        rows += sum(len(y) for y, _ in raw)
        fronts = [FrontIntegral(y, x, edges, radius) for y, x in raw]
        for label, arms in specimen["arms"].items():
            need(set(arms) == set(radii), "all residual radii")
            drift = None if label == "independent" else Q(label)
            old = parent["specimens"][name]
            independent = Q(old["independent"]["at_drift"][label]["minimum"])
            nominal = Q(old["nominal"]["at_drift"][label]["minimum"])
            for r, card in arms.items():
                residual = Q(r)
                lower, count = cover_bound(card["cover"], fronts, radius, residual, spans, allowance, cap, drift)
                upper = witness_rate(card["witness"], fronts, radius, residual, spans, allowance, cap, drift)
                need(independent <= Q(card["lower"]) == max(lower, independent) <= Q(card["upper"]) == upper <= nominal,
                     "global rate enclosure and parent ordering")
                need(0 <= card["bisections"] <= plan["maximum_bisections_per_case"]
                     and card["bisections"] + 1 == len(card["cover"]), "certified bisection count")
                met = upper - max(lower, independent) <= tolerance
                need(met == card["within_tolerance"] and
                     (met or card["bisections"] == plan["maximum_bisections_per_case"]), "declared stop rule")
                need(residual != radius or upper == lower == independent, "exact independent-shift control")
                cases += 1
                converged += met
                cells += len(card["cover"])
                cycles_checked += count
    need(rows == cplan["expected_coordinate_rows"], "all source coordinate rows")
    return {"status": "PASS", "audited_coordinate_rows": rows, "verified_cases": cases,
            "within_tolerance": converged, "covering_cells": cells, "lower_bound_cycles": cycles_checked}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, cplan, settings, curvature, parent, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    result = audit(plan, cplan, settings, curvature, parent, study, args.freeze_sha256)
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")
