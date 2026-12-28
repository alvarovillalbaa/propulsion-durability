"""Exact minimax amplitude for a required ordered sign reversal."""

from fractions import Fraction as Q
from itertools import combinations, pairwise


ZERO = (Q(0), Q(0))


def outward_paths(count, pivot):
    return range(pivot, -1, -1), range(pivot, count)


def evaluate(line, x):
    return line[0] + x * line[1]


def branch_lines(intervals, position, widening):
    return [{ZERO} | {
        ((intervals[i][0] - intervals[j][1]) / abs(position[j] - position[i]),
         -2 * widening / abs(position[j] - position[i]))
        for path in outward_paths(len(intervals), k) for i, j in combinations(path, 2)
    } for k in range(len(intervals))]


def envelope(branches, domain):
    lower, upper = domain
    lines = sorted(set.union(*branches))
    cuts = {lower, upper}
    for (a, b), (c, d) in combinations(lines, 2):
        if b != d:
            x = (c - a) / (b - d)
            if lower < x < upper:
                cuts.add(x)
    pieces = []
    for left, right in pairwise(sorted(cuts)):
        midpoint = (left + right) / 2
        values = {line: evaluate(line, midpoint) for line in lines}
        supports = [max(sorted(arm), key=values.__getitem__) for arm in branches]
        support = min(supports, key=values.__getitem__)
        if pieces and pieces[-1]["line"] == support:
            pieces[-1]["bow_mm"][1] = right
        else:
            pieces.append({"bow_mm": [left, right], "line": support})
    return pieces


def witness(branches, intervals, locations, allowance, bow):
    branches_at_bow = [max(evaluate(line, bow) for line in arm) for arm in branches]
    pivot = min(range(len(branches)), key=branches_at_bow.__getitem__)
    margin = branches_at_bow[pivot]
    correction = allowance * bow
    history = [None] * len(intervals)
    history[pivot] = intervals[pivot][0] - correction
    for path in outward_paths(len(intervals), pivot):
        for a, b in pairwise(path):
            history[b] = max(intervals[b][0] - correction, history[a] - margin * abs(locations[b] - locations[a]))
            if history[b] > intervals[b][1] + correction:
                raise ValueError("infeasible contrast at sharp amplitude")
    return {"minimum": margin, "pivot": pivot, "branch_margins": branches_at_bow, "contrast_history_mm2": history}


def reversal(history, locations):
    increments = [(b - a) / (end - start)
                  for (a, b), (start, end) in zip(pairwise(history), pairwise(locations), strict=True)]
    return max((Q(0), *(min(a, -b) for a, b in combinations(increments, 2))))
