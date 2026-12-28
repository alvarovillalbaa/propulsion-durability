"""Exact projections and branch bounds for the finite donor screen."""

from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from typing import NamedTuple


class Fit(NamedTuple):
    horizon: int
    steady: Q
    transient: Q
    explained: Q


class Case(NamedTuple):
    corner: int
    fit: Fit
    lower: Q
    centre: Q
    upper: Q


def feature(grid, horizon):
    result = []
    for a,b in zip(grid,grid[1:]):
        end = min(b, horizon)
        result.append((end-a)*(1-Q(a+end,2*horizon)) if end>a else Q(0))
    return tuple(result)


def gram(step, basis, donors):
    return donors*len(basis)*step**2, donors*step*sum(basis), donors*sum(x*x for x in basis)


def fit_at(horizon, moments, ty, xy):
    tt,tx,xx = moments
    determinant = tt*xx-tx*tx
    if determinant<=0 or min(ty,xy)<=0:
        raise ValueError('registered full-rank basis and positive observed increments required')
    steady = (xx*ty-tx*xy)/determinant
    transient = (tt*xy-tx*ty)/determinant
    if steady<0:
        steady,transient = Q(0),xy/xx
    elif transient<0:
        steady,transient = ty/tt,Q(0)
    bases = tt*steady+tx*transient-ty
    slope = tx*steady+xx*transient-xy
    assert min(steady,transient,bases,slope)>=0 and steady*bases==transient*slope==0
    return Fit(horizon,steady,transient,steady*ty+transient*xy)


def differences(ordinates):
    return [b-a for a,b in zip(ordinates,ordinates[1:])]


def choose_fit(horizons, grams, totals):
    fitted = [fit_at(H,g,totals[0],xy) for H,g,xy in zip(horizons,grams,totals[1:],strict=True)]
    return max(fitted,key=lambda fit:(fit.explained,-fit.horizon))


def corner_ordinates(boxes, number):
    n = len(boxes[0])-1
    return [[box[0][0],*(r[(number>>(i*n+j))&1] for j,r in enumerate(box[1:]))] for i,box in enumerate(boxes)]


def corner_fits(grid, boxes, horizons):
    """Accumulate the ordinate-linear normal equations in Gray-code order."""
    n = len(grid)-1
    step = grid[1]-grid[0]
    assert all(b-a==step for a,b in zip(grid,grid[1:]))
    donor_count = len(boxes)
    weights = [(0,)*(n-1)+(step,)]
    grams = []
    for H in horizons:
        basis = feature(grid,H)
        grams.append(gram(step,basis,donor_count))
        weights.append(tuple(x-y for x,y in zip(basis,(*basis[1:],Q(0)),strict=True)))
    ranges = [x for box in boxes for x in box[1:]]
    forms = [w*donor_count for w in weights]
    values = [sum(k*a for k,(a,_) in zip(w,ranges,strict=True)) for w in forms]
    steps = [tuple(w[i]*(b-a) for w in forms) for i,(a,b) in enumerate(ranges)]
    old_code = 0
    for ordinal in range(1<<len(ranges)):
        code = ordinal^(ordinal>>1)
        mask = old_code^code
        if mask:
            change = steps[mask.bit_length()-1]
            sign = 1 if code&mask else -1
            values = [a+sign*b for a,b in zip(values,change,strict=True)]
        yield code,choose_fit(horizons,grams,values)
        old_code = code


def prediction(grid, fit, H):
    base = fit.steady*(grid[1]-grid[0])
    return [base+fit.transient*x for x in feature(grid,H)]


class Transfer:
    def __init__(self, grid, boxes, donor_duration, target_duration):
        self.grid = grid
        self.boxes = boxes
        self.duration_ratio = Q(target_duration,donor_duration)
        self.centres = differences([sum(box)/2 for box in boxes])
        self.endpoints = [(b-c,d-a) for (a,c),(b,d) in zip(boxes,boxes[1:])]

    def predictions(self, fit):
        return (prediction(self.grid,fit,fit.horizon),
                prediction(self.grid,fit,fit.horizon*self.duration_ratio))

    def marginal(self, corner, fit):
        x,y = self.predictions(fit)
        lower = upper = centre = Q(0)
        for a,b,mid,(lo,hi) in zip(x,y,self.centres,self.endpoints,strict=True):
            diffs = [abs(a-z)-abs(b-z) for z in (lo,hi)]
            lower += min(diffs)
            upper += max(diffs)
            centre += abs(a-mid)-abs(b-mid)
        n = len(x)
        return Case(corner,fit,lower/n,centre/n,upper/n)

    def exact_extrema(self, cases, joint):
        """Visit only candidates whose outer bound can beat an attained result."""
        cache, choices = {}, {}
        for side, sign in (('lower',1),('upper',-1)):
            ordered = sorted(cases,key=lambda c:(sign*getattr(c,side),c.corner))
            best = None
            visited = 0
            for case in ordered:
                outer = getattr(case,side)
                if best is not None and sign*outer>=sign*best['MAE_difference_mm']:
                    break
                if case.corner not in cache:
                    exact = joint(self.boxes,*self.predictions(case.fit))
                    assert case.lower<=exact['lower']['MAE_difference_mm']<=case.centre<=exact['upper']['MAE_difference_mm']<=case.upper
                    cache[case.corner] = exact
                result = cache[case.corner][side]
                if best is None or sign*result['MAE_difference_mm']<sign*best['MAE_difference_mm']:
                    best = {**result,'corner':case.corner,'fit':dict(case.fit._asdict())}
                visited += 1
            assert best is not None and (visited==len(ordered) or sign*getattr(ordered[visited],side)>=sign*best['MAE_difference_mm'])
            choices[side] = {**best,'active_joint_searches':visited,'corners_pruned':len(ordered)-visited}
        return choices,len(cache)


def summarise(cases, transfer, joint):
    counts = Counter('cycle_clock_lower' if c.centre<0 else 'block_clock_lower' if c.centre>0 else 'tie' for c in cases)
    a,b = (choose(cases,key=lambda c:c.centre) for choose in (min,max))
    exact,opened = transfer.exact_extrema(cases,joint)
    return {'target_centre':{'sign_counts':dict(counts),
                             'lower':{'corner':a.corner,'difference_mm':a.centre},
                             'upper':{'corner':b.corner,'difference_mm':b.centre}},
            'joint_target':exact,'distinct_joint_solves':opened}


def scan(grid, donor_boxes, horizons, targets, joint):
    report = {name:[] for name in targets}
    horizon_counts = Counter()
    token = sha256()
    count = 0
    for corner,fit in corner_fits(grid,donor_boxes,horizons):
        horizon_counts[fit.horizon] += 1
        values = [corner,*fit]
        for name,transfer in targets.items():
            case = transfer.marginal(corner,fit)
            report[name].append(case)
            values.extend((case.lower,case.centre,case.upper))
        token.update((':'.join(map(str,values))+'\n').encode())
        count += 1
    assert count==1<<sum(len(box)-1 for box in donor_boxes)
    return {'corners':count,'selected_horizons':dict(horizon_counts),'fit_and_outer_bound_sha256':token.hexdigest(),
            'targets':{name:summarise(cases,targets[name],joint) for name,cases in report.items()}}
