"""Exact minimax layout with a specified number of unavailable readings."""

from fractions import Fraction as Q
from itertools import pairwise
from typing import NamedTuple


class Edge(NamedTuple):
    source: int
    target: int
    constant: Q
    coefficient: Q


def gap_rate(rise, fall):
    return rise * fall / (rise + fall)


def cover(sites, width, rise, fall):
    return max(fall * sites[0], rise * (width - sites[-1]),
               *(gap_rate(rise, fall) * (b - a) for a, b in pairwise(sites)))


def constraints(count, missing, width, spacing, rise, fall):
    if not 0 <= missing < count or spacing <= 0 or (count - 1) * spacing > width or min(rise, fall) <= 0:
        raise ValueError("feasible spacing, a surviving reading and positive directed caps required")
    skip = missing + 1
    edges = [Edge(1, 0, Q(0), Q(0)), Edge(0, count, width, Q(0)),
             Edge(0, skip, Q(0), Q(1) / fall), Edge(count - missing, 0, -width, Q(1) / rise)]
    edges.extend(Edge(i + 1, i, -spacing, Q(0)) for i in range(1, count))
    edges.extend(Edge(i, i + skip, Q(0), Q(1) / gap_rate(rise, fall)) for i in range(1, count - skip + 1))
    return edges


def cycle_bounds(edges, count):
    graph = [[edge for edge in edges if edge.source == i] for i in range(count + 1)]
    terms = []

    def visit(start, current, visited, chain, constant, weight):
        for edge in graph[current]:
            if edge.target < start:
                continue
            intercept = constant + edge.constant
            slope = weight + edge.coefficient
            trail = (*chain, edge)
            if edge.target == start:
                if not slope and intercept < 0:
                    raise ValueError("inconsistent radius-independent constraints")
                if slope:
                    terms.append((-intercept / slope, trail))
            elif edge.target not in visited:
                visit(start, edge.target, visited | {edge.target}, trail, intercept, slope)

    for start in range(count + 1):
        visit(start, start, {start}, (), Q(0), Q(0))
    return terms


def potentials(edges, radius, count):
    distances = [Q(0)] * (count + 1)
    for _ in range(count):
        for i, j, b, slope in edges:
            distances[j] = min(distances[j], distances[i] + b + slope * radius)
    if any(distances[j] > distances[i] + b + slope * radius for i, j, b, slope in edges):
        raise ValueError("infeasible covering radius")
    return tuple(value - distances[0] for value in distances[1:])


def solve(count, missing, width, spacing, rise, fall):
    edges = constraints(count, missing, width, spacing, rise, fall)
    terms = cycle_bounds(edges, count)
    radius, witness = max(terms, key=lambda item: item[0])
    sites = potentials(edges, radius, count)
    return sites, radius, witness, len(terms)
