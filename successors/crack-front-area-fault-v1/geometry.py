"""Optimize grid geometry and verify a continuous lower bound."""

from fractions import Fraction as Q
from itertools import combinations, pairwise


def gap_cost(sites, width):
    return sites[0] ** 2 + (width - sites[-1]) ** 2 + sum((b-a)**2 for a, b in pairwise(sites)) / Q(2)


def worst_omission(sites, width, missing):
    options = []
    for omit in combinations(range(len(sites)), missing):
        kept = tuple(x for k,x in enumerate(sites) if k not in omit)
        options.append((gap_cost(kept, width), omit))
    return max(options)


def grid_search(width, spacing, count, omitted):
    doubled_span = 2 * width
    keep = [s for s in combinations(range(count), count-omitted)]
    best = None
    considered = 0
    for before in combinations(range(0, width, 2), count//2):
        sites = (*before, *((width,) if count % 2 else ()), *(doubled_span-x for x in reversed(before)))
        if any(b-a < spacing*2 for a,b in pairwise(sites)):
            continue
        considered += 1
        worst = 0
        for indices in keep:
            penalty = 2 * (sites[indices[0]]**2 + (doubled_span - sites[indices[-1]])**2)
            penalty += sum((sites[j]-sites[i])**2 for i,j in pairwise(indices))
            worst = max(worst, penalty)
            if best is not None and worst >= best[0]:
                break
        if best is None or worst < best[0]:
            best = worst, sites
    return {"sites_mm": tuple(Q(x, 2) for x in best[1]), "worst_gap_cost_mm2": Q(best[0], 8),
            "considered_layouts": considered}


def certify_six(raw):
    points = tuple(map(Q, raw["unconstrained_stationary_coordinates_per_span"]))
    weights = tuple(map(Q, raw["weights"]))
    if min(weights) < 0 or sum(weights) != 1:
        raise ValueError("quadratic sum must be a convex combination")
    value = Q(0)
    grad = [Q(0)] * len(points)
    for w, drops in zip(weights, raw["omitted_position_pairs_zero_indexed"], strict=True):
        live = [i for i in range(len(points)) if i not in drops]
        value += w * gap_cost([points[i] for i in live], Q(1))
        grad[live[0]] += 2*w*points[live[0]]
        grad[live[-1]] += 2*w*(points[live[-1]]-1)
        for i,j in pairwise(live):
            slope = w*(points[j]-points[i])
            grad[i] -= slope
            grad[j] += slope
    if any(grad) or value != Q(raw["geometric_lower_bound_per_span_squared"]) or value <= Q(1,6):
        raise ValueError("six-site lower bound must follow from an exact stationary minimum")
    return value
