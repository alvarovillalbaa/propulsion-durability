"""Certify paired extrema by exact spatial integration and directional derivatives."""

from fractions import Fraction as Q
from itertools import combinations, pairwise
import json

from run_registration import HERE, bind, digest, encode, need, read


def integrate_at(sites, width, slope, readings, trend, sign, tilt):
    total = left = right = Q(0)
    for a,b in pairwise((Q(0),*sites,width)):
        forms = []
        for x,y in zip(sites,readings,strict=True):
            rate = sign*(Q(1,2)-x/width)
            gradient = slope if x<=a else -slope
            constant = sign*(y-trend*x)+rate*tilt-gradient*x
            forms.append((constant,gradient,rate))
        edges = {a,b}
        for (c,m,_),(d,n,_) in combinations(forms,2):
            if m!=n and a<(x:=(d-c)/(m-n))<b:
                edges.add(x)
        for lo,hi in pairwise(sorted(edges)):
            center = (lo+hi)/2
            terms = [(c+m*center,v) for c,m,v in forms]
            value = min(x for x,_ in terms)
            tied = [v for x,v in terms if x==value]
            total += (hi-lo)*value
            left += (hi-lo)*max(tied)
            right += (hi-lo)*min(tied)
    return total,left,right


def admissible(sites,width,fit,readings,cap,noise):
    p,m,d = fit
    trend,k = (p-m)/2,(p+m)/2
    lo,hi = -cap,cap
    corrected = [y-trend*x for x,y in zip(sites,readings,strict=True)]
    for i,j in combinations(range(len(sites)),2):
        length = sites[j]-sites[i]
        delta = corrected[j]-corrected[i]
        lower = delta-k*length-d-2*noise
        upper = delta+k*length+d+2*noise
        lo,hi = max(lo,lower/(length/width)),min(hi,upper/(length/width))
    return lo,hi


def polygon(caps,drift):
    (l1,h1),(l2,h2) = caps
    faces = [(1,0,h1),(-1,0,-l1),(0,1,h2),(0,-1,-l2)]
    if drift is not None:
        faces.extend(((1,-1,drift),(-1,1,drift)))
    return faces


def inside(faces,point):
    x,y = point
    return all(a*x+b*y<=c for a,b,c in faces)


def vertices(faces,cuts=()):
    for (a,b,c),(d,e,f) in combinations((*faces,*cuts),2):
        det = a*e-b*d
        if det:
            x,y = (c*e-b*f)/det,(a*f-c*d)/det
            if inside(faces,(x,y)):
                yield x,y


def optimal(faces,point,partials):
    need(inside(faces,point),"retained extremal tilt is feasible")
    x,y = point
    candidates = set(vertices(faces,((1,0,x),(0,1,y)))) | {point}
    for u,v in candidates:
        # The derivative is linear within each quadrant. Axis cuts
        # check extremes inside each quadrant as well as polygon corners.
        derivative = 0
        for movement,(_,back,forward) in zip((u-x,v-y),partials,strict=True):
            derivative += movement*(forward if movement>=0 else back)
        need(derivative<=0,"nonpositive feasible directional derivative for a concave objective")
    return len(candidates)


def compatible(shape,p,m,d):
    lower_rise,lower_fall = None,None
    for x,y in zip(shape.positions,shape.extension,strict=True):
        a,b = y-p*x,-y-m*x
        if lower_rise is not None and (a-lower_rise>d or b-lower_fall>d):
            return False
        lower_rise = a if lower_rise is None else min(lower_rise,a)
        lower_fall = b if lower_fall is None else min(lower_fall,b)
    return True


def verify_pair(card,earlier,later,sites,width,fit,plan,frames):
    p,m,d = fit
    trend,k = (p-m)/2,(p+m)/2
    shift,a_cap,e,absolute = (Q(plan[x]) for x in ("shift_mm","edge_to_edge_tilt_mm","local_error_mm","pointwise_error_mm"))
    records = (earlier,later)
    keys = [x["target"] for x in records]
    shapes = [frames[tuple(key)] for key in keys]
    truth = shapes[1][1]-shapes[0][1]
    need([card["earlier"],card["later"]]==keys and truth==Q(card["true_change_mm2"]),"same source changes")
    reads = [tuple(map(Q,x["readings_mm"])) for x in records]
    need(all(readings==tuple(shape.at(x) for x in sites) for readings,(shape,_) in zip(reads,shapes,strict=True)),
         "archived readings at the same fixed sites")
    need(card["front_members"]==[compatible(s,*fit) for s,_ in shapes],"same source tube memberships")
    caps = [admissible(sites,width,fit,row,a_cap,e) for row in reads]
    need(json.loads(encode(caps))==card["tilt_domains_mm"],"exact feasible camera tilts")

    def value(index,sign,t):
        return integrate_at(sites,width,k,reads[index],trend,sign,t)

    independent = None
    if all(admissible(sites,width,fit,r,Q(0),absolute)==(0,0) for r in reads):
        carry = 2*width*(d+absolute)
        independent = (-value(0,1,Q(0))[0]-value(1,-1,Q(0))[0]-carry,
                        value(0,-1,Q(0))[0]+value(1,1,Q(0))[0]+carry)
    old = card["arms"]["pointwise"]
    need(old is None if independent is None else tuple(map(Q,old["bounds_mm2"]))==independent,
         "independent pointwise integrated interval")
    verified = derivative_checks = 0
    definitions = (("affine_free",None,2*shift),("shared_shift",None,Q(0)),
                   ("bounded_drift",Q(plan["bounded_drift"]["tilt_change_mm"]),
                    min(2*shift,Q(plan["bounded_drift"]["shift_change_mm"]))),
                   ("shared_shift_and_tilt",Q(0),Q(0)))
    for name,drift,axial in definitions:
        faces = polygon(caps,drift)
        arm = card["arms"][name]
        need((arm is not None)==bool(list(vertices(faces))),"all and only feasible registration arms")
        if arm is None:
            continue
        expected = []
        for key,sign0,sign1,multiplier in (("lower",1,-1,-1),("upper",-1,1,1)):
            point = tuple(map(Q,arm["extremal_tilts_mm"][key]))
            partials = (value(0,sign0,point[0]),value(1,sign1,point[1]))
            derivative_checks += optimal(faces,point,partials)
            expected.append(multiplier*(partials[0][0]+partials[1][0]+width*(2*(d+e)+axial)))
            verified += 1
        need(expected==list(map(Q,arm["bounds_mm2"])),"independent certified extrema")
    included = {name:r is not None and Q(r["bounds_mm2"][0])<=truth<=Q(r["bounds_mm2"][1])
                for name,r in card["arms"].items()}
    need(card["included"]==included,"same covered archive values")
    return verified,derivative_checks


def main():
    plan = read(HERE/"protocol.json")
    result = read(HERE/"results/study.json")
    need(result["freeze_sha256"]==digest(HERE/"freeze.json"),"same paired study freeze")
    parent,(source,benchmark,_),prior = bind(plan)
    width = Q(plan["span_mm"])
    frames,rows = parent.read_archive(source,benchmark,width)
    need(rows==result["source_rows"],"independent source decoding count")
    scores = cases = derivatives = 0
    primary = {}
    for label,fold in prior["folds"].items():
        original = fold["designs"]["area_fit_center_sites"]
        sites,fit = (tuple(map(Q,original[k])) for k in ("sites_mm","fit_rise_fall_diameter"))
        records = original["by_axial_error"][plan["pointwise_error_mm"]]["cases"]
        audited = result["folds"][label]
        for card,(early,late) in zip([*audited["adjacent"],audited["first_to_last"]],
                                    [*pairwise(records),(records[0],records[-1])],strict=True):
            proof,checks = verify_pair(card,early,late,sites,width,fit,plan,frames)
            scores += proof
            derivatives += checks
            cases += 1
        for arm in plan["arms"]:
            selected = [r for r in audited["adjacent"] if r["arms"][arm] is not None]
            spans = [tuple(map(Q,r["arms"][arm]["bounds_mm2"])) for r in selected]
            expected = {"bounded":len(selected),"contradictory":len(audited["adjacent"])-len(selected),
                        "included":sum(x["included"][arm] for x in selected),
                        "positive_lower":sum(lo>0 for lo,_ in spans),
                        "mean_width_mm2":sum(hi-lo for lo,hi in spans)/len(spans) if spans else None}
            need(audited["summary"][arm]==json.loads(encode(expected)),"all aggregate decisions")
            if label=="40_to_50_Nm" and arm in ("bounded_drift","shared_shift_and_tilt"):
                def narrower(r):
                    fixed,new = r["arms"]["affine_free"],r["arms"][arm]
                    if fixed is None or new is None:
                        return False
                    a,b = map(Q,fixed["bounds_mm2"])
                    c,d = map(Q,new["bounds_mm2"])
                    return d-c < b-a
                primary[arm] = sum(narrower(r) for r in audited["adjacent"])
    met = all(v==7 and result["folds"]["40_to_50_Nm"]["summary"][arm]["included"]==7 for arm,v in primary.items())
    need(result["primary"]=={"criterion_met":met,"strictly_narrower_adjacent_pairs":primary} and cases==16,
         "recomputed primary and full pair roster")
    print(json.dumps({"status":"PASS","paired_roles":cases,"independent_rational_extrema":scores,
                      "feasible_direction_checks":derivatives,"source_rows":rows}))


if __name__=="__main__":
    main()
