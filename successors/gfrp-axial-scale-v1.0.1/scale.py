"""Exact finite axial-scale model and translated dual support."""

from bisect import bisect_left,bisect_right
from fractions import Fraction as Q
from functools import cache
from itertools import combinations


OBJECTIVE = {"r":Q(-1)}


def grid(frames, shifts, strip):
    left,right = strip
    return sorted(set(strip)|{y-shift for curve,shift in zip(frames,shifts,strict=True)
                              for y in curve.positions if left+shift<y<right+shift})


def chord_residual(curve, strip, y, shift):
    left,right = strip
    t = (y-left)/(right-left)
    return curve.at(y+shift) - (1-t)*curve.at(left+shift) - t*curve.at(right+shift)


def model_rows(frames, cycles, shifts, strip, width, error, common=False):
    n = len(frames)
    scales = ["s"]*n if common else [f"s{i}" for i in range(n)]
    variables = ["r",*dict.fromkeys(scales),*(f"u{i}{side}" for i in range(1,n) for side in "LR")]
    rows = [{"row_id":"r:max","coefficients":{"r":Q(1)},"bound":Q(1)}]
    for name in dict.fromkeys(scales):
        rows.extend([{"row_id":f"{name}:{sign}","coefficients":{name:Q(sign),"r":Q(-1)},"bound":Q(sign)}
                     for sign in (-1,1)])
    left,right = strip
    pad = 2*error

    @cache
    def residual(i,y):
        return chord_residual(frames[i],strip,y,shifts[i])

    for i,j in combinations(range(n),2):
        knots = grid((frames[i],frames[j]),(shifts[i],shifts[j]),strip)
        for y in knots:
            t = (y-left)/(right-left)
            signs = {scales[i]:-residual(i,y)}
            signs[scales[j]] = signs.get(scales[j],Q(0))+residual(j,y)
            signs.update({f"u{j}L":1-t,f"u{j}R":t})
            if i:
                signs.update({f"u{i}L":t-1,f"u{i}R":-t})
            rhs = (pad if i else Q(0), (cycles[j]-cycles[i])*width + (pad if i else 2*pad))
            for sign,bound in zip((-1,1),rhs,strict=True):
                rows.append({"row_id":f"p:{i}:{j}:{y}:{sign}",
                             "coefficients":{k:sign*v for k,v in signs.items() if v},
                             "bound":bound})
    return variables,rows


def dual_geometry(dual):
    fixed = [Q(0),Q(0)]
    ordinates = [{},{}]
    for row,weight in dual:
        if row.startswith("p:"):
            _,_,_,y,sign = row.split(":")
            y,w = Q(y),weight*int(sign)
            for i,factor in enumerate((-1,1)):
                ordinates[i][y] = ordinates[i].get(y,Q(0))+factor*w
        elif row.startswith("s"):
            name,sign = row.split(":")
            fixed[int(name[1:])] += weight*int(sign)
    return fixed,ordinates


def weighted_min(curve, strip, domain, ordinates):
    lo,hi = domain
    left,right = strip
    coeff = {y:w for y,w in ordinates.items() if w}
    for y in strip:
        s = sum(w*((right-t) if y==left else (t-left))/(right-left) for t,w in ordinates.items())
        coeff[y] = coeff.get(y,Q(0))-s
    coeff = {y:w for y,w in coeff.items() if w}
    events = {lo,hi}
    for y in coeff:
        a,b = bisect_right(curve.positions,y+lo),bisect_left(curve.positions,y+hi)
        events.update(x-y for x in curve.positions[a:b])
    return min(sum(w*curve.at(y+offset) for y,w in coeff.items()) for offset in events)


def bound_from_probe(frames, strip, box, proof, incumbent):
    fixed,ordinates = dual_geometry([(name,Q(w)) for name,w in proof["dual"]])
    minima = [f+weighted_min(curve,strip,domain,terms)
              for f,curve,domain,terms in zip(fixed,frames,box,ordinates,strict=True)]
    adjustment = sum(-m*(1+incumbent if m<0 else 1-incumbent) for m in minima)
    return max(Q(0),min(incumbent,Q(proof["point"]["r"])-adjustment)),minima


def triangle_radius(first, second, threshold):
    lo,hi = first
    low,high = second
    return max(Q(0),*((value-threshold)/span for value,span in
                ((low-hi,abs(low)+abs(hi)),(lo-high,abs(lo)+abs(high))) if span))


def shift_box(radius,path):
    box = [(-radius,radius),(-radius,radius)]
    for k,side in enumerate(path):
        index = k%2
        a,b = box[index]
        center = (a+b)/2
        box[index] = (a,center) if side=="0" else (center,b)
    return box
