"""Uniform distance to a Lipschitz class and its optimum probe width."""

from fractions import Fraction as Q
from typing import NamedTuple


class Active(NamedTuple):
    defect: Q
    shortest: Q
    longest: Q


def active_defect(curve, slope):
    """Return the exact maximum pair excess and its active separations."""
    low = high = None
    best = Active(Q(0), Q(0), Q(0))
    for x, v in zip(curve.positions, curve.extension, strict=True):
        minus, plus = v - slope * x, v + slope * x
        if low is not None:
            for diff, first, last in ((minus - low[0], low[1], low[2]), (high[0] - plus, high[1], high[2])):
                if diff > best.defect:
                    best = Active(diff, x - last, x - first)
                elif diff == best.defect:
                    best = Active(diff, min(best.shortest, x - last), max(best.longest, x - first))
        if low is None or minus < low[0]:
            low = (minus, x, x)
        elif minus == low[0]:
            low = (minus, low[1], x)
        if high is None or plus > high[0]:
            high = (plus, x, x)
        elif plus == high[0]:
            high = (plus, high[1], x)
    return best


class Width(NamedTuple):
    slope: Q
    radius: Q
    width: Q
    left_gradient: Q
    right_gradient: Q


def evaluate(curves, slope, cover):
    scores = [active_defect(curve, slope) for curve in curves]
    peak = max(s.defect for s in scores)
    active = [s for s in scores if s.defect == peak]
    return Width(slope, peak / 2, slope * cover + peak,
                 cover - max(s.longest for s in active), cover - min(s.shortest for s in active))


def minimize(curves, cover, ceiling, limit=64):
    lo = evaluate(curves, Q(0), cover)
    hi = evaluate(curves, ceiling, cover)
    if hi.radius:
        raise ValueError("raw donor cap must make the discrepancy vanish")
    if lo.right_gradient >= 0:
        return lo, lo.width, 2
    if hi.left_gradient <= 0:
        return hi, hi.width, 2
    best = min((lo, hi), key=lambda f: (f.width, f.slope))
    lower = Q(0)
    for count in range(3, limit + 3):
        left_intercept = lo.width - lo.right_gradient * lo.slope
        right_intercept = hi.width - hi.left_gradient * hi.slope
        pivot = (left_intercept - right_intercept) / (hi.left_gradient - lo.right_gradient)
        if not lo.slope < pivot < hi.slope:
            raise ValueError("opposing supporting lines meet inside the bracket")
        lower = max(lower, left_intercept + lo.right_gradient * pivot)
        trial = evaluate(curves, pivot, cover)
        best = min((best, trial), key=lambda f: (f.width, f.slope))
        if trial.width < lower:
            raise ValueError("supporting lower bound exceeds an attained value")
        if trial.left_gradient <= 0 <= trial.right_gradient or best.width == lower:
            return best, best.width, count
        if trial.right_gradient < 0:
            lo = trial
        else:
            hi = trial
    return best, lower, limit + 2
