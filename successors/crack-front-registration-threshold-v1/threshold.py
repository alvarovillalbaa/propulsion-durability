"""Certify zero-rate feasibility over the common transverse center."""

from collections import deque
from fractions import Fraction as Q

from graph import pivot_constraints, potential_or_cycle
from span import clipped


def solve_zero_pivots(intervals, positions, coefficient, bow, drift):
    cycles = []
    for pivot in range(len(intervals)):
        edges = list(pivot_constraints(intervals, positions, pivot, coefficient, bow, drift=drift, rate=None))
        potential, cycle = potential_or_cycle(edges, 2 * len(intervals) + 1, Q(0))
        if potential is not None:
            values = [value - potential[-1] for value in potential[:-1]]
            return (pivot, values[:len(intervals)], values[len(intervals):]), []
        cycles.append([edge.name for edge in cycle])
    return None, cycles


def zero_probe(radius, cap, centers, evaluate):
    """Either exclude the full domain or attain a true shared-center witness."""
    for center in centers:
        witness = evaluate(center, center, witness=True)
        if witness is not None:
            return {"status": "feasible", "witness": witness, "center_splits": 0}
    pending = deque([(-radius, radius)])
    cover = []
    splits = 0
    while pending:
        left, right = pending.popleft()
        cycles = evaluate(left, right, witness=False)
        if cycles is not None:
            cover.append({"center_domain_mm": [left, right], "pivot_cycles": cycles})
            continue
        middle = (left + right) / 2
        witness = evaluate(middle, middle, witness=True)
        if witness is not None:
            return {"status": "feasible", "witness": witness, "center_splits": splits}
        if splits == cap:
            return {"status": "indeterminate", "center_splits": splits}
        pending.extend(((left, middle), (middle, right)))
        splits += 1
    return {"status": "excluded", "cover": sorted(cover, key=lambda leaf: leaf["center_domain_mm"][0]),
            "center_splits": splits}


def bounds(probe, ceiling, tolerance, iterations):
    """Maintain a certified radius or drift bracket under monotone relaxation."""
    lower, upper = Q(0), ceiling
    excluded = probe(lower)
    tested = 1
    if excluded["status"] == "feasible":
        return {"lower": lower, "upper": lower, "lower_endpoint": {"status": "domain_floor"},
                "upper_endpoint": excluded, "probe_count": tested, "within_tolerance": True}
    feasible = probe(upper)
    tested += 1
    if feasible["status"] != "feasible":
        raise ValueError("Required parent upper witness was not recovered")
    for _ in range(iterations):
        if upper - lower <= tolerance:
            break
        midpoint = (upper + lower) / 2
        trial = probe(midpoint)
        tested += 1
        if trial["status"] == "indeterminate":
            # If the midpoint lands on a non-rational contact, retain it
            # as unresolved and test the two sides without moving past it.
            left, right = (lower + midpoint) / 2, (midpoint + upper) / 2
            earlier, later = probe(left), probe(right)
            tested += 2
            if earlier["status"] != "excluded" or later["status"] != "feasible":
                break
            lower, excluded, upper, feasible = left, earlier, right, later
        elif trial["status"] == "excluded":
            lower, excluded = midpoint, trial
        else:
            upper, feasible = midpoint, trial
    if excluded["status"] == "indeterminate":
        excluded = {"status": "domain_floor", "zero_probe": excluded}
    return {"lower": lower, "upper": upper, "lower_endpoint": excluded, "upper_endpoint": feasible,
            "probe_count": tested, "within_tolerance": upper - lower <= tolerance}


def at_center(projected, positions, coefficient, bow, radius, drift, residual, left, right, *, witness):
    domain = clipped(left, right, residual, radius)
    extrema = [p.extrema(*domain) for p in projected]
    intervals = [(lo[0], hi[0]) for lo, hi in extrema]
    history, cycles = solve_zero_pivots(intervals, positions, coefficient, bow, drift)
    if not witness:
        return cycles if history is None else None
    if history is None:
        return None
    pivot, contrast, errors = history
    return {"center_mm": left, "rate": Q(0), "pivot": pivot,
            "shift_brackets_mm": [sorted((lo[1], hi[1])) for lo, hi in extrema],
            "corrected_contrast_mm2": contrast, "bow_contribution_mm2": errors}
