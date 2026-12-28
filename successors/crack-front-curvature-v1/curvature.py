"""Sharp curvature thresholds from independent per-image contrast intervals."""

from fractions import Fraction as Q
from itertools import accumulate, combinations


def chains(count, model, pivot=None):
    if model == "no_center_dominance":
        return [list(range(count))]
    if model == "no_outer_dominance":
        return [list(reversed(range(count)))]
    if model == "no_outer_then_center" and pivot is not None:
        return [list(range(pivot, -1, -1)), list(range(pivot, count))]
    raise ValueError("invalid history shape")


def threshold(intervals, required_chains, span):
    comparisons = [(intervals[i][0] - intervals[j][1], i, j)
                   for chain in required_chains for i, j in combinations(chain, 2)]
    gap, i, j = max(comparisons, key=lambda row: row[0], default=(Q(0), None, None))
    return (2 * gap / span, (i, j)) if gap > 0 else (Q(0), None)


def feasible_history(intervals, required_chains, bow, span):
    allowance = bow * span / 4
    targets = [None] * len(intervals)
    for chain in required_chains:
        lower = (intervals[i][0] - allowance for i in chain)
        for index, value in zip(chain, accumulate(lower, max), strict=True):
            if value > intervals[index][1] + allowance:
                raise ValueError("infeasible history witness")
            targets[index] = value
    if any(t is None for t in targets):
        raise ValueError("incomplete history witness")
    return targets


def history_bound(cycles, extrema, model, span):
    intervals = [(lo[0], hi[0]) for lo, hi in extrema]
    pivots = range(len(cycles)) if model == "no_outer_then_center" else (None,)
    trials = []
    for pivot in pivots:
        bow, conflict = threshold(intervals, chains(len(cycles), model, pivot), span)
        trials.append({"pivot_cycle": None if pivot is None else cycles[pivot],
                       "bow_mm": bow,
                       "conflict_cycles": None if conflict is None else [cycles[i] for i in conflict]})
    index = min(range(len(trials)), key=lambda i: trials[i]["bow_mm"])
    selected = trials[index]
    pivot = index if model == "no_outer_then_center" else None
    targets = feasible_history(intervals, chains(len(cycles), model, pivot), selected["bow_mm"], span)
    witness = []
    for cycle, wanted, (lo, hi) in zip(cycles, targets, extrema, strict=True):
        measured = min(max(wanted, lo[0]), hi[0])
        correction = (wanted - measured) * 32 / span**3
        if measured == lo[0]:
            shift_box = [lo[1], lo[1]]
        elif measured == hi[0]:
            shift_box = [hi[1], hi[1]]
        else:
            shift_box = sorted((lo[1], hi[1]))
        witness.append({"cycle": cycle, "corrected_contrast_mm2": wanted,
                        "uncorrected_target_mm2": measured, "shift_bracket_mm": shift_box,
                        "axial_second_derivative_per_mm": correction})
    return {"trials": trials, "selected": selected, "witness": witness}


def pair_record(cycles, extrema, i, j, span, budgets):
    lo = extrema[j][0][0] - extrema[i][1][0]
    hi = extrema[j][1][0] - extrema[i][0][0]
    intervals = {}
    for bow in budgets:
        widening = bow * span / 2
        a, b = lo - widening, hi + widening
        intervals[str(bow)] = {"interval_mm2": [a, b],
                               "sign": "outer" if a > 0 else "center" if b < 0 else "unresolved"}
    return {"cycles": [cycles[i], cycles[j]], "adjacent": j == i+1,
            "erase_strict_sign_at_bow_mm": 2 * max(Q(0), lo, -hi) / span, "budgets": intervals}
