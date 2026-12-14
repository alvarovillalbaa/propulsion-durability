"""Exact enclosure of a continuous donor reading box."""

from fractions import Fraction as Q
from math import isqrt, lcm
from typing import NamedTuple


class Form(NamedTuple):
    weights: tuple[int, ...]
    divisor: int

    @classmethod
    def compile(cls, coefficients, donor_scale):
        common = lcm(*(v.denominator for v in coefficients))
        return cls(tuple(int(v * common) for v in coefficients), common * donor_scale)

    def range(self, box):
        lower = upper = 0
        for weight, (lo, hi) in zip(self.weights, box, strict=True):
            a, b = weight * lo, weight * hi
            lower += min(a, b)
            upper += max(a, b)
        return Q(lower, self.divisor), Q(upper, self.divisor)


class Model(NamedTuple):
    horizon: int
    steady: Form
    transient: Form
    covariance: tuple[Q, ...]
    variance: Q
    delta: tuple[Form, ...]
    summed: tuple[Form, ...]
    sensitivity: tuple[Q, ...]


def outward(box, scale):
    return tuple((lo.numerator * scale // lo.denominator,
                  -(-hi.numerator * scale // hi.denominator)) for lo, hi in box)


def split(box, axis):
    lo, hi = box[axis]
    pivot = (lo + hi) // 2
    if not lo < pivot < hi:
        raise ValueError("split must produce two proper covering children")
    return (box[:axis] + ((lo, pivot),) + box[axis + 1:],
            box[:axis] + ((pivot, hi),) + box[axis + 1:])


def design(grid, horizon, ratio, scale, parent):
    step = grid[1] - grid[0]
    x = parent.feature(grid, horizon)
    z = parent.feature(grid, horizon * ratio)
    tt, tx, xx = parent.gram(step, x, 1)
    variance = xx - tx * tx / tt
    moments = tuple(a - b for a, b in zip(x, (*x[1:], Q(0)), strict=True))
    end = (Q(0),) * (len(x) - 1) + (Q(step),)
    cov = tuple(k - tx * t / tt for k, t in zip(moments, end, strict=True))
    gain = tuple(c / variance for c in cov)
    base = tuple((t - tx * g) / tt for t, g in zip(end, gain, strict=True))
    spread = [tuple((a - b) * g for g in gain) for a, b in zip(x, z, strict=True)]
    summed = [tuple(2 * step * r + (a + b) * g for r, g in zip(base, gain, strict=True))
              for a, b in zip(x, z, strict=True)]
    weights = tuple(sum(map(abs, row)) for row in zip(*spread, *summed, strict=True))
    return Model(horizon, Form.compile(base, scale), Form.compile(gain, scale), cov, variance,
                 tuple(Form.compile(v, scale) for v in spread),
                 tuple(Form.compile(v, scale) for v in summed), weights)


def inverse_norm(variance, precision):
    lower = isqrt(precision**2 * variance.denominator // variance.numerator)
    lo, hi = Q(lower, precision), Q(lower + 1, precision)
    assert lo**2 * variance <= 1 <= hi**2 * variance
    return lo, hi


def comparisons(models, precision, scale):
    norms = {m.horizon: inverse_norm(m.variance, precision) for m in models}
    return {(a.horizon, b.horizon): Form.compile(tuple(
        v * norms[a.horizon][0] - w * norms[b.horizon][1]
        for v, w in zip(a.covariance, b.covariance, strict=True)), scale)
        for a in models for b in models if a != b}


def envelope(model, box):
    """Rewrite clipped score bounds as two synthetic forecasts and a constant."""
    points = []
    for spread, summed in zip(model.delta, model.summed, strict=True):
        low, high = spread.range(box)
        total = summed.range(box)[1]
        assert 0 <= low <= high
        points.append(((total + low) / 2, (total - high) / 2, (high - low) / 2))
    return tuple(zip(*points, strict=True))


def target_bound(target, points, threshold, joint, audit=False):
    a, b, shift = points
    offset = sum(shift)
    minima = [lo - prev_hi for (_, prev_hi), (lo, _) in zip(target, target[1:])]
    # Each term is nonincreasing in the observed increment when exposure >= blocks.
    marginal = (offset + sum(abs(e - y) - abs(f - y)
                             for e, f, y in zip(a, b, minima, strict=True))) / len(a)
    if marginal <= threshold:
        return marginal, "marginal"
    scale = lcm(*(q.denominator for q in (*a, *b, *(q for pair in target for q in pair))))
    x, y = [tuple(int(q * scale) for q in arm) for arm in (a, b)]
    fixed = [tuple(int(q * scale) for q in edge) for edge in target]
    if audit:
        nodes = joint.independent_candidates(fixed, x, y)
        states = dict.fromkeys(nodes[-1], 0)
        for i in reversed(range(len(x))):
            states = {p: max(v + abs(x[i] - q + p) - abs(y[i] - q + p)
                             for q, v in states.items()) for p in nodes[i]}
    else:
        nodes = joint.candidates(fixed, x, y)
        states = dict.fromkeys(nodes[0], 0)
        for layer, exposure, blocks in zip(nodes[1:], x, y, strict=True):
            states = {q: max(v + abs(exposure - q + p) - abs(blocks - q + p)
                             for p, v in states.items()) for q in layer}
    return (Q(max(states.values()), scale) + offset) / len(a), "joint"


class Certificate:
    def __init__(self, grid, donor, target, horizons, ratio, plan, parent, joint):
        self.grid, self.donor, self.target = grid, donor, target
        self.horizons, self.ratio = horizons, ratio
        self.plan, self.parent, self.joint = plan, parent, joint
        self.scale = plan["outward_donor_scale_per_mm"]
        self.threshold = Q(plan["certification_threshold_mm"])
        self.root = outward(donor[1:], self.scale)
        self.models = [design(grid, H, ratio, self.scale, parent) for H in horizons[:-1]]
        self.positivity = {m.horizon: [form.range(self.root)[0] for form in (m.steady, m.transient)]
                           for m in self.models}
        assert min(min(v) for v in self.positivity.values()) > 0
        shorter, longer = [parent.feature(grid, H) for H in horizons[-2:]]
        span_ratio = (longer[0] - longer[-1]) / (shorter[0] - shorter[-1])
        intercept = longer[0] - span_ratio * shorter[0]
        assert span_ratio > 0 and all(
            b == intercept + span_ratio * a for a, b in zip(shorter, longer, strict=True))
        self.spanning_columns = [intercept, span_ratio]
        self.pairs = comparisons(self.models, plan["score_inverse_norm_scale"], self.scale)

    def bounds(self, box, audit=False):
        results = []
        for m in self.models:
            adverse = [k.horizon for k in self.models if k != m
                       and self.pairs[k.horizon, m.horizon].range(box)[0] > 0]
            if not adverse:
                bound, method = target_bound(self.target, envelope(m, box), self.threshold,
                                             self.joint, audit)
                results.append((m.horizon, bound, method))
        assert results
        return results

    def fit(self, donor):
        increments = self.parent.differences(donor)
        step = self.grid[1] - self.grid[0]
        bases = [self.parent.feature(self.grid, H) for H in self.horizons]
        return self.parent.choose_fit(self.horizons,
                                      [self.parent.gram(step, b, 1) for b in bases],
                                      [step * sum(increments), *(sum(x * y for x, y in zip(
                                          basis, increments, strict=True)) for basis in bases)])

    def midpoint_witness(self, box):
        values = [Q(0)] + [min(end, max(start, Q(a + b, 2 * self.scale)))
                           for (a, b), (start, end) in zip(box, self.donor[1:], strict=True)]
        fit = self.fit(values)
        transfer = self.parent.Transfer(self.grid, self.target, 1, self.ratio)
        if transfer.marginal(0, fit).upper < 0:
            return None
        a, b = transfer.predictions(fit)
        bound, _ = target_bound(self.target, (a, b, [Q(0)] * len(a)), self.threshold, self.joint)
        if bound < 0:
            return None
        config = self.joint.bounds(self.target, a, b)["upper"]
        assert config["MAE_difference_mm"] == bound
        return {"donor_ordinates_mm": values, "horizon_cycles": fit.horizon, **config}


def search(certificate):
    splits = 0
    witness = None
    threshold = certificate.threshold

    def visit(box, depth):
        nonlocal splits, witness
        bounds = certificate.bounds(box)
        horizon, upper, _ = max(bounds, key=lambda arm: arm[1])
        if upper <= threshold:
            return None
        if witness is None:
            witness = certificate.midpoint_witness(box)
        if witness is not None or splits == certificate.plan["max_donor_splits"] or depth == certificate.plan["max_depth"]:
            return None
        weights = next(m.sensitivity for m in certificate.models if m.horizon == horizon)
        active = [i for i, (lo, hi) in enumerate(box) if hi - lo > 1]
        if not active:
            return None
        axis = max(active, key=lambda i: ((box[i][1] - box[i][0]) * weights[i], -i))
        splits += 1
        left, right = split(box, axis)
        return [axis, visit(left, depth + 1), visit(right, depth + 1)]

    tree = visit(certificate.root, 0)
    return tree, witness, splits
