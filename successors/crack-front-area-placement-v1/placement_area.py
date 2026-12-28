"""Sharp paired area limits under a shared or drifting probe translation."""

from fractions import Fraction as Q


def coefficients(sites, values, span, fit, noise, area_interval):
    """(constant, linear, quadratic) for each single-frame endpoint."""
    rise,fall,d = fit
    interval = area_interval(sites,values,span,*fit,noise)
    if interval is None:
        return None
    s,k = (rise-fall)/2,(rise+fall)/2
    corrected = [y-s*x for x,y in zip(sites,values,strict=True)]

    def edge_change(data):
        left = min(v+k*x for x,v in zip(sites,data,strict=True))
        right = min(v+k*(span-x) for x,v in zip(sites,data,strict=True))
        return left-right

    return ((interval[0],-edge_change([-x for x in corrected])-s*span,-k),
            (interval[1],edge_change(corrected)-s*span,k))


def point_value(card,delta):
    return tuple(c+delta*(b+delta*a) for c,b,a in card)


def strip_vertices(radius,drift):
    weights = set()
    for endpoint in (-radius,radius):
        for other in (max(-radius,endpoint-drift),min(radius,endpoint+drift)):
            weights.update(((endpoint,other),(other,endpoint)))
    return tuple(sorted(weights))


def bounds(a,b,vertices):
    if a is None or b is None:
        return None
    pairs = [(point_value(a,x),point_value(b,y)) for x,y in vertices]
    return min(new[0]-old[1] for old,new in pairs),max(new[1]-old[0] for old,new in pairs)


def score_group(images,sites,width,fit,radius,plan,project):
    """Retain all placements, including failures and infeasible arms."""
    r = Q(radius)
    shifts = sorted({r*Q(x) for x in plan["shifts_per_radius"]})
    drift = r*Q(plan["drift_cap_per_radius"])
    error = Q(plan["axial_error_mm"])
    if sites[0]-r <= 0 or sites[-1]+r >= width:
        raise ValueError("Complete shifted layout needs interior margin")
    vertices = {"as_commanded":((Q(0),Q(0)),),
                "independent":strip_vertices(r,2*r),
                "bounded_drift":strip_vertices(r,drift),
                "shared":strip_vertices(r,Q(0))}
    rows = []
    nominal = None
    for pattern in ("zero","alternating"):
        phases = [[],[]]
        for j,shape in enumerate(images):
            for delta in shifts:
                observation = tuple(shape.at(x+delta)+(error*(-1)**(i+j) if pattern=="alternating" else 0)
                                    for i,x in enumerate(sites))
                phases[j].append((delta,observation))
        for x,first in phases[0]:
            for y,last in phases[1]:
                possible = {"known_positions":((x,y),),**vertices}
                if x!=y:
                    del possible["shared"]
                if abs(y-x)>drift:
                    del possible["bounded_drift"]
                found = project(sites,width,fit,error,first,last,possible)
                row = {"pattern":pattern,"shift_mm":(x,y),"intervals_mm2":found}
                rows.append(row)
                if pattern=="zero" and x==y==0:
                    nominal = row
    if nominal is None:
        raise ValueError("A nominal pair control is required")
    return {"nominal":nominal,"rows":rows}
