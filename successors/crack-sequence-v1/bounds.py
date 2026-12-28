"""Exact-rational Taylor/atanh bounds rounded outward to a dyadic grid."""
from fractions import Fraction as Q
from functools import lru_cache

BITS = 96
SCALE = 2**BITS


def floor(q):
    q = Q(q); return q.numerator*SCALE//q.denominator


def ceil(q):
    q = Q(q); return -((-q.numerator*SCALE)//q.denominator)


class I:
    def __init__(self, lo, hi=None):
        if isinstance(lo, I) and hi is None:
            self.a, self.b = lo.a, lo.b
        else:
            self.a, self.b = floor(lo), ceil(lo if hi is None else hi)
        if self.a > self.b:
            raise ValueError('ordered bounds')

    @property
    def lo(self):
        return Q(self.a, SCALE)

    @property
    def hi(self):
        return Q(self.b, SCALE)

    def __add__(self, value):
        b = I(value); return I(self.lo+b.lo, self.hi+b.hi)

    __radd__ = __add__

    def __sub__(self, value):
        b = I(value); return I(self.lo-b.hi, self.hi-b.lo)

    def __mul__(self, value):
        b = I(value); pairs = [a*c for a in (self.lo, self.hi) for c in (b.lo, b.hi)]
        return I(min(pairs), max(pairs))

    __rmul__ = __mul__

    def __truediv__(self, value):
        b = I(value)
        if b.lo <= 0 <= b.hi:
            raise ValueError('zero denominator')
        return self*I(1/b.hi, 1/b.lo)

    def dump(self):
        return [self.a, self.b]


@lru_cache(maxsize=512)
def exp_point(x):
    x = Q(x)
    if not 0 <= x <= 1:
        raise ValueError('registered exp domain [0,1]')
    term = Q(1); total = term
    for k in range(1, 48):
        term *= x/k; total += term
    next_term = term*x/48
    return total, total+next_term/(1-x/49)


def exp(value):
    x = I(value)
    return I(exp_point(x.lo)[0], exp_point(x.hi)[1])


def log_point(x):
    x = Q(x)
    if not Q(1, 4) <= x <= 4:
        raise ValueError('registered log domain [1/4,4]')
    y = (x-1)/(x+1); term = y; total = Q(0)
    for k in range(128):
        total += term/(2*k+1); term *= y*y
    error = 2*abs(term)/(257*(1-y*y))
    return 2*total-error, 2*total+error


def log(value):
    x = I(value)
    return I(log_point(x.lo)[0], log_point(x.hi)[1])
