"""Solve a scalar-parametric system of exact difference constraints."""

from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import pairwise


@dataclass(frozen=True)
class Edge:
    name: str
    source: int
    target: int
    intercept: Q
    slope: Q = Q(0)


def potential_or_cycle(edges, size, parameter):
    values = [Q(0)] * size
    previous = [None] * size
    weights = [edge.intercept - parameter * edge.slope for edge in edges]
    for _ in range(size):
        newest = None
        for edge, weight in zip(edges, weights, strict=True):
            value = values[edge.source] + weight
            if value > values[edge.target]:
                values[edge.target] = value
                previous[edge.target] = edge
                newest = edge.target
        if newest is None:
            return values, []
    cursor = newest
    for _ in range(size):
        cursor = previous[cursor].source
    start = cursor
    cycle = [previous[cursor]]
    while cycle[-1].source != start:
        cycle.append(previous[cycle[-1].source])
    cycle.reverse()
    if sum(edge.intercept - parameter * edge.slope for edge in cycle) <= 0:
        raise ValueError("Expected a strict positive cycle")
    return None, cycle


def minimum_parameter(edges, size):
    parameter = Q(0)
    proof = []
    while True:
        values, cycle = potential_or_cycle(edges, size, parameter)
        if values is not None:
            return parameter, values, proof
        intercept = sum(edge.intercept for edge in cycle)
        slope = sum(edge.slope for edge in cycle)
        proof = [edge.name for edge in cycle]
        if slope == 0:
            return None, None, proof
        # Each iteration advances to a strict new cycle root. There are
        # finitely many simple cycles and the cursor always extracts one.
        parameter = intercept / slope


def pivot_constraints(intervals, positions, pivot, allowance, absolute_bow, *, drift, rate):
    size = len(intervals)
    origin = 2 * size
    box = allowance * absolute_bow
    for i, (lower, upper) in enumerate(intervals):
        bias = size + i
        yield Edge(f"box_lower:{i}", origin, bias, -box)
        yield Edge(f"box_upper:{i}", bias, origin, -box)
        yield Edge(f"intrinsic_lower:{i}", bias, i, lower)
        yield Edge(f"intrinsic_upper:{i}", i, bias, -upper)
    for i, (left, right) in enumerate(pairwise(positions)):
        span = right - left
        ahead, behind = (i + 1, i) if i < pivot else (i, i + 1)
        if rate is None:
            yield Edge(f"pivot_rate:{i}", ahead, behind, Q(0), span)
        else:
            yield Edge(f"pivot_rate:{i}", ahead, behind, -rate * span)
        if rate is not None or drift is not None:
            delta = allowance * span
            intercept, slope = (Q(0), delta) if rate is not None else (-drift * delta, Q(0))
            yield Edge(f"drift_forward:{i}", size + i, size + i + 1, intercept, slope)
            yield Edge(f"drift_reverse:{i}", size + i + 1, size + i, intercept, slope)


def solve_pivots(intervals, positions, allowance, absolute_bow, *, drift=None, rate=None):
    size = len(intervals)
    rows = []
    for pivot in range(size):
        edges = list(pivot_constraints(intervals, positions, pivot, allowance, absolute_bow, drift=drift, rate=rate))
        parameter, potential, proof = minimum_parameter(edges, 2 * size + 1)
        row = {"minimum": parameter, "cycle": proof}
        if potential is not None:
            values = [value - potential[-1] for value in potential[:-1]]
            row.update(contrast_mm2=values[:size], bow_contribution_mm2=values[size:])
        rows.append(row)
    eligible = [i for i, row in enumerate(rows) if row["minimum"] is not None]
    chosen = min(eligible, key=lambda i: rows[i]["minimum"], default=None)
    return {"minimum": rows[chosen]["minimum"] if chosen is not None else None,
            "attaining_pivot": chosen, "pivots": rows}
