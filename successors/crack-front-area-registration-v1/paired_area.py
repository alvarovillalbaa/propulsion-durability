"""Exact area-change extrema under coupled affine image registration."""

from fractions import Fraction as Q
from itertools import combinations, pairwise


def domain(sites, readings, width, rise, fall, diameter, error, cap):
    lo, hi = -cap, cap
    margin = diameter+2*error
    for (x,u),(y,v) in combinations(zip(sites,readings,strict=True),2):
        length = y-x
        lo = max(lo,width*(v-u-rise*length-margin)/length)
        hi = min(hi,width*(v-u+fall*length+margin)/length)
    return lo,hi


def coefficient_lines(sites, readings, width, trend, sign):
    return [(sign*(y-trend*x),sign*(Q(1,2)-x/width)) for x,y in zip(sites,readings,strict=True)]


def breakpoints(groups, sites, width, slope, lo, hi):
    cuts = {lo,hi}
    for left,right in pairwise((Q(0),*sites,width)):
        for group in groups:
            for edge in (left,right):
                lines = [(intercept+slope*abs(edge-x),rate)
                         for x,(intercept,rate) in zip(sites,group,strict=True)]
                for (u,v),(p,q) in combinations(lines,2):
                    if v!=q:
                        z = (p-u)/(v-q)
                        if lo<z<hi:
                            cuts.add(z)
    return sorted(cuts)


def maximize_1d(groups, interval, geometry, integrate):
    sites,width,slope = geometry

    def value(a):
        return sum(integrate(sites,tuple(c+m*a for c,m in group),width,slope) for group in groups)

    knots = breakpoints(groups,*geometry,*interval)
    values = [value(a) for a in knots]
    best = max(zip(values,knots),key=lambda point:(point[0],-point[1]))
    for (lo,hi),(left,right) in zip(pairwise(knots),pairwise(values),strict=True):
        mid = value((lo+hi)/2)
        quadratic = 2*(left+right-2*mid)
        linear = right-left-quadratic
        if quadratic>0:
            raise ValueError("Integrated upper cones must be concave")
        if quadratic<0:
            t = -linear/(2*quadratic)
            if 0<t<1:
                candidate = left+t*(linear+quadratic*t),lo+t*(hi-lo)
                best = max((best,candidate),key=lambda point:(point[0],-point[1]))
    return best


def maximize_pair(early, late, a, b, geometry, integrate, drift):
    first,x = maximize_1d([early],a,geometry,integrate)
    second,y = maximize_1d([late],b,geometry,integrate)
    if drift is None or abs(y-x)<=drift:
        return first+second,(x,y)

    candidates = []
    # If an unconstrained optimum is outside the strip, an optimum
    # on the feasible rectangle can be attained on a strip face.
    for change in sorted({-drift,drift}):
        lo,hi = max(a[0],b[0]-change),min(a[1],b[1]-change)
        if lo<=hi:
            shifted = [(c+m*change,m) for c,m in late]
            value,t = maximize_1d([early,shifted],(lo,hi),geometry,integrate)
            candidates.append((value,(t,t+change)))
    return max(candidates,key=lambda r:(r[0],tuple(-a for a in r[1])),default=None)


def apply_arm(geometry, first, last, feasible, offset_change, tilt_change, tube, integrate):
    if any(lo>hi for lo,hi in feasible):
        return None
    lower = maximize_pair(first[0],last[1],*feasible,geometry,integrate,tilt_change)
    upper = maximize_pair(first[1],last[0],*feasible,geometry,integrate,tilt_change)
    if lower is None or upper is None:
        return None
    correction = geometry[1]*(2*tube+offset_change)
    return {"bounds_mm2":(-lower[0]-correction,upper[0]+correction),
            "extremal_tilts_mm":{"lower":lower[1],"upper":upper[1]}}


def compare(sites, width, fit, before, after, limits, integrate):
    rise,fall,diameter = fit
    shift,tilt,local,b_drift,a_drift = limits
    trend,slope = (rise-fall)/2,(rise+fall)/2
    geometry = sites,width,slope
    caps = [domain(sites,r,width,*fit,local,tilt) for r in (before,after)]
    first,last = [[coefficient_lines(sites,r,width,trend,sign) for sign in (1,-1)] for r in (before,after)]
    arms = {
        "affine_free":(2*shift,None),
        "shared_shift":(Q(0),None),
        "bounded_drift":(min(2*shift,b_drift),a_drift),
        "shared_shift_and_tilt":(Q(0),Q(0)),
    }
    results = {tag:apply_arm(geometry,first,last,caps,b,a,diameter+local,integrate)
               for tag,(b,a) in arms.items()}
    return caps,results
