"""Directed Decimal100 enclosures with explicit correctly-rounded transcendental pads."""
from decimal import Decimal as D, localcontext, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as Q
from functools import lru_cache

PREC = 100


def rounded(fn, mode):
    with localcontext() as ctx:
        ctx.prec = PREC
        ctx.rounding = mode
        return fn()


def point(q):
    q = Q(q)
    return (rounded(lambda: D(q.numerator) / D(q.denominator), ROUND_FLOOR),
            rounded(lambda: D(q.numerator) / D(q.denominator), ROUND_CEILING))


def add(a, b):
    return rounded(lambda: a[0] + b[0], ROUND_FLOOR), rounded(lambda: a[1] + b[1], ROUND_CEILING)


def sub(a, b):
    return rounded(lambda: a[0] - b[1], ROUND_FLOOR), rounded(lambda: a[1] - b[0], ROUND_CEILING)


def mul(a, b):
    return (min(rounded(lambda x=x, y=y: x * y, ROUND_FLOOR) for x in a for y in b),
            max(rounded(lambda x=x, y=y: x * y, ROUND_CEILING) for x in a for y in b))


def div(a, b):
    if b[0] <= 0 <= b[1]:
        raise ValueError('interval denominator crosses zero')
    return (min(rounded(lambda x=x, y=y: x / y, ROUND_FLOOR) for x in a for y in b),
            max(rounded(lambda x=x, y=y: x / y, ROUND_CEILING) for x in a for y in b))


@lru_cache(maxsize=32)
def log(q):
    a = point(q)
    if a[0] <= 0:
        raise ValueError('positive logarithm')
    with localcontext() as ctx:
        ctx.prec = PREC
        return a[0].ln().next_minus(), a[1].ln().next_plus()


def power(base, exponent):
    base, exponent = Q(base), Q(exponent)
    if exponent.denominator == 1:
        return point(base ** int(exponent))
    a = mul(point(exponent), log(base))
    with localcontext() as ctx:
        ctx.prec = PREC
        return a[0].exp().next_minus(), a[1].exp().next_plus()


def ratio(s, a, b, c, d):
    s, a, b, c, d = map(Q, [s, a, b, c, d])
    if not 0 < a < b or not 0 < c < d:
        raise ValueError('ordered positive integral endpoints')
    if s == 0:
        return tuple(map(Q, div(log(b / a), log(d / c))))
    if s.denominator == 1:
        value = (b ** int(s) - a ** int(s)) / (d ** int(s) - c ** int(s))
        return value, value
    return tuple(map(Q, div(sub(power(b, s), power(a, s)), sub(power(d, s), power(c, s)))))


def compare(s, target):
    lo, hi = ratio(s, 2, 5, 1, 2)
    if hi < target:
        return -1
    if lo > target:
        return 1
    if lo == hi == target:
        return 0
    raise ValueError('root sign numerically unresolved')


@lru_cache(maxsize=128)
def root(target, steps=120, doublings=20):
    target = Q(target)
    if target <= 0:
        raise ValueError('positive timing ratio')
    lo, hi = Q(-1), Q(1)
    for _ in range(doublings + 1):
        if compare(lo, target) <= 0:
            break
        lo *= 2
    else:
        raise ValueError('lower root search cap')
    for _ in range(doublings + 1):
        if compare(hi, target) >= 0:
            break
        hi *= 2
    else:
        raise ValueError('upper root search cap')
    if compare(lo, target) == 0:
        return lo, lo
    if compare(hi, target) == 0:
        return hi, hi
    for _ in range(steps):
        mid = (lo + hi) / 2
        value = compare(mid, target)
        if value == 0:
            return mid, mid
        if value < 0:
            lo = mid
        else:
            hi = mid
    return lo, hi
