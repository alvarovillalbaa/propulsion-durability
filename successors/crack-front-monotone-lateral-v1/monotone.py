"""Use pair projections to bound variable-rate monotone registration paths."""

from fractions import Fraction as Q
from itertools import combinations

from graph import solve_pivots
from joint import extrema


def projected_travel(cap, span, total, multiple):
    return cap if multiple == "unbounded" else min(cap, cap * Q(multiple) * span / total)


def segment_path(positions, i, j, first, last):
    return tuple(first + (last - first) * min(Q(1), max(Q(0), (c - positions[i]) / (positions[j] - positions[i])))
                 for c in positions)


def pair_cards(fronts, positions, radius, cap, multiple, timing):
    cards = []
    for i, j in combinations(range(len(fronts)), 2):
        allowed = projected_travel(cap, positions[j] - positions[i], positions[-1] - positions[0], multiple)
        limits = extrema((fronts[i], fronts[j]), timing, radius, allowed)
        cards.append({"indices": [i, j], "pair_travel_cap_mm": allowed, "extrema_mm2_and_shifts": limits})
    return cards


def pivot_requirements(cards, positions, coefficient, bow):
    floors = []
    for p in range(len(positions)):
        terms = [Q(0)]
        for card in cards:
            i, j = card["indices"]
            low, high = (point[0] for point in card["extrema_mm2_and_shifts"])
            required = low if j <= p else -high if i >= p else Q(0)
            if required > 2 * bow * coefficient:
                terms = None
                break
            terms.append(required / (coefficient * (positions[j] - positions[i])))
        floors.append(max(terms) if terms is not None else None)
    return floors


def literal_fit(fronts, positions, shifts, coefficient, bow):
    measured = [front.at(s) for front, s in zip(fronts, shifts, strict=True)]
    report = solve_pivots([(v, v) for v in measured], positions, coefficient, bow, rate=Q(0))
    index = report["attaining_pivot"]
    if index is None:
        return None
    row = report["pivots"][index]
    return {"shifts_mm": shifts, "pivot": index, "drift": report["minimum"],
            "corrected_contrast_mm2": row["contrast_mm2"], "bow_contribution_mm2": row["bow_contribution_mm2"]}


def enclose(fronts, positions, radius, cap, multiple, direction, coefficient, bow, affine):
    timing = (Q(1), Q(0)) if direction == "decreasing" else (Q(0), Q(1))
    cards = pair_cards(fronts, positions, radius, cap, multiple, timing)
    floors = pivot_requirements(cards, positions, coefficient, bow)
    lower = min(value for value in floors if value is not None)
    trials = {tuple(affine)}
    for card in cards:
        i, j = card["indices"]
        for _, s, w in card["extrema_mm2_and_shifts"]:
            trials.add(segment_path(positions, i, j, s + timing[0] * w, s + timing[1] * w))
    winners = (literal_fit(fronts, positions, x, coefficient, bow) for x in sorted(trials))
    best = min((w for w in winners if w is not None), key=lambda w: (w["drift"], w["shifts_mm"]))
    upper = best["drift"]
    return {"lower": lower, "upper": upper, "exact": lower == upper, "pair_ranges": cards,
            "pivot_floors": floors, "trial_paths": len(trials), "witness": best}
