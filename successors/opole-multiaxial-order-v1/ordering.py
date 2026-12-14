"""Compute the exact minimax discrepancy and maximum compatible subsets."""

from collections import deque
from fractions import Fraction as Q


def physical_mode(stress, zero):
    _, _, sa, ta = stress
    return "bending" if not ta else "torsion" if abs(sa) <= zero else "combined"


def coordinates(stress, rule, zero):
    sm, tm, sa, ta = stress
    sa = abs(sa) if abs(sa) > zero else Q(0)
    if rule == "von_mises_amplitudes":
        return (sa * sa + 3 * ta * ta,)
    extras = {"component_amplitudes": (), "axial_mean": (sm,), "shear_mean": (tm,), "both_means": (sm, tm)}
    return (sa, ta) + extras[rule]


def chain_and_antichain(edges, addresses):
    right_mate = {}

    def augment(left, seen):
        for right in edges[left]:
            if right in seen:
                continue
            seen.add(right)
            if right not in right_mate or augment(right_mate[right], seen):
                right_mate[right] = left
                return True
        return False

    for left in range(len(edges)):
        augment(left, set())
    left_mate = {left: right for right, left in right_mate.items()}
    left_reached = set(range(len(edges))) - left_mate.keys()
    right_reached = set()
    queue = deque(sorted(left_reached))
    while queue:
        left = queue.popleft()
        for right in edges[left]:
            if left_mate.get(left) == right or right in right_reached:
                continue
            right_reached.add(right)
            matched = right_mate.get(right)
            if matched is not None and matched not in left_reached:
                left_reached.add(matched)
                queue.append(matched)

    chains = []
    for v in range(len(edges)):
        if v in right_mate:
            continue
        chain = []
        while v is not None:
            chain.append(addresses[v])
            v = left_mate.get(v)
        chains.append(chain)
    antichain = [addresses[v] for v in sorted(left_reached - right_reached)]
    return chains, antichain


def screen(rows, rule, zero, factors):
    origins = [row for row, *_ in rows]
    vectors = [coordinates(stress, rule, zero) for _, stress, _, _ in rows]
    cuts = [lives for _, _, lives, _ in rows]
    events = [event for _, _, _, event in rows]
    incoming_max = cuts.copy()
    limiting = Q(1)
    forcing_pair = None
    conflicts = {factor: [[] for _ in rows] for factor in factors}
    for i, current in enumerate(vectors):
        for j, other in enumerate(vectors):
            if i == j or not all(a >= b for a, b in zip(current, other, strict=True)):
                continue
            incoming_max[j] = max(incoming_max[j], cuts[i])
            if events[j] and cuts[i] * limiting.denominator > cuts[j] * limiting.numerator:
                limiting = Q(cuts[i], cuts[j])
                forcing_pair = [origins[i], origins[j]]
            if events[j]:
                for factor in factors:
                    if cuts[i] > factor**2 * cuts[j]:
                        conflicts[factor][i].append(j)
    budgets = {}
    for factor, edges in conflicts.items():
        chains, witness = chain_and_antichain(edges, origins)
        if len(chains) != len(witness):
            raise ValueError("Chain cover and feasible subset must attain the same count")
        budgets[str(factor)] = {
            "minimum_excluded_rows": len(rows) - len(witness),
            "chain_cover": chains,
            "admitted_row_witness": witness,
        }
    return {
        "records": len(rows), "runouts": events.count(0), "factor_squared": str(limiting),
        "forcing_pair": forcing_pair,
        "whole_cohort_scaled_life_witness": [[row, str(cycles)] for row, cycles in zip(origins, incoming_max, strict=True)],
        "budgets": budgets,
    }
