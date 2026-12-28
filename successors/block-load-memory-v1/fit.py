"""Profile the nonnegative steady rates and fit one transient coefficient."""

from fractions import Fraction as Q
from typing import NamedTuple


class Moments(NamedTuple):
    tt: Q
    tx: Q
    xx: Q
    ty: Q
    xy: Q


def feature(t, previous, current, mode, duration):
    if mode == 'constant':
        return Q(0)
    step = previous-current
    factor = {'age': Q(1), 'downstep': max(Q(0), step), 'upstep': max(Q(0), -step)}[mode]
    n = min(t, duration)
    return factor * Q(n*(2*duration-n), 2*duration)


def statistics(blocks, mode, duration):
    totals = {}
    for previous, block in blocks:
        tt, tx, xx, ty, xy = totals.get(block.load, Moments(*([Q(0)]*5)))
        weights = Q(1, len(block.points))
        for t, y in block.points:
            x = feature(t, previous, block.load, mode, duration)
            tt += weights*t*t
            tx += weights*t*x
            xx += weights*x*x
            ty += weights*t*y
            xy += weights*x*y
        totals[block.load] = Moments(tt, tx, xx, ty, xy)
    return totals


def steady(m, gamma):
    return max(Q(0), (m.ty-gamma*m.tx)/m.tt)


def coefficients(totals):
    moments = tuple(totals.values())

    def derivative(gamma):
        return sum(gamma*m.xx-m.xy+steady(m, gamma)*m.tx for m in moments)

    left = Q(0)
    gradient = derivative(left)
    if gradient >= 0:
        return left, {g: steady(m, left) for g, m in totals.items()}
    knots = sorted({m.ty/m.tx for m in moments if m.ty > 0 and m.tx > 0})
    for right in knots:
        after = derivative(right)
        if after >= 0:
            gamma = left-gradient*(right-left)/(after-gradient)
            return gamma, {g: steady(m, gamma) for g, m in totals.items()}
        left, gradient = right, after
    gamma = left-gradient/sum(m.xx for m in moments)
    return gamma, {g: steady(m, gamma) for g, m in totals.items()}
