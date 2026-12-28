"""Audit literal fronts, donor support and global widening by difference cycles."""

import csv
from collections import Counter
from decimal import Decimal
from fractions import Fraction as Q
from functools import cache
from itertools import combinations, pairwise, product

from run_transfer import COMMON, ROSTER, TARGET, admit, arguments, bind, encode, need, recorded
from audit_drive import bounds_at, literal_rows
from audit_offsets import cycle_indices, read_rates, viable
from audit_robust import extreme_candidates, literal_geometry, pair_bounds
from audit_spatial import Profile
from shared import Chain


def read_target(path):
    with path.open(newline="",encoding="ascii") as stream:
        rows=csv.reader(stream,strict=True)
        need(next(rows)==["Crack Extension [mm]","Y-coordinate [mm]"],"literal DEM_02 header")
        x,y=zip(*((Q(Decimal(a)),Q(Decimal(b))) for a,b in rows),strict=True)
    need(all(a<b for a,b in pairwise(y)),"literal transverse coordinate order")
    return Profile(y,x)


def support(centers,width):
    return [(g,g) for g in centers]+[(a,b) for a,b in pairwise(centers) if b-a==width]


def line(values, bounds, x):
    a,b=bounds
    if a==b:
        return values[a]
    return ((b-x)*values[a]+(x-a)*values[b])/(b-a)


def cell_bands(rates,centers,width,ratio):
    native=support(centers,width)
    mult=(Q(1),ratio) if ratio!=1 else (Q(1),)
    cells=set()
    for parts in product(native,repeat=len(mult)):
        lo=max(a/s for (a,b),s in zip(parts,mult,strict=True))
        hi=min(b/s for (a,b),s in zip(parts,mult,strict=True))
        if lo>hi:
            continue
        cuts={lo,hi}
        for s, interval in zip(mult,parts,strict=True):
            for a,b in combinations(rates.values(),2):
                left=line(a,interval,s*lo)-line(b,interval,s*lo)
                right=line(a,interval,s*hi)-line(b,interval,s*hi)
                if left*right<0:
                    cuts.add((right*lo-left*hi)/(right-left))
        segments=list(pairwise(sorted(cuts))) if lo<hi else [(lo,lo)]
        for a,b in segments:
            values=[]
            for s, interval in zip(mult,parts,strict=True):
                before=[line(track,interval,s*a) for track in rates.values()]
                after=[line(track,interval,s*b) for track in rates.values()]
                values.append(((min(before),min(after)),(max(before),max(after))))
            if ratio==1:
                values*=2
            cells.add((a,b,*values))
    return sorted(cells)


@cache
def cycle_templates(frames):
    edges={}
    for i in range(frames):
        edges[frames,i]=[(frames,i,"radius"),(frames,i,"edge")]
        edges[i,frames]=[(i,frames,"radius")]
    for i in range(frames-1):
        edges[i,i+1]=[(i,i+1,"rate_upper")]
        edges[i+1,i]=[(i+1,i,"rate_lower")]
    return [(cycle,{k for _,_,k in cycle}) for cycle in cycle_indices(edges,frames+1)]


def graph_constraints(chain,band,radius,widening):
    count=len(chain.clearances)
    lower,upper=band
    weights={}
    for j,c in enumerate(chain.clearances):
        weights[count,j,"radius"]=(radius,radius)
        weights[j,count,"radius"]=(radius,radius)
        weights[count,j,"edge"]=(c,c)
    for i,((a,b),n) in enumerate(zip(chain.observed,chain.spans,strict=True)):
        weights[i,i+1,"rate_upper"]=tuple(n*(u-b+widening) for u in upper)
        weights[i+1,i,"rate_lower"]=tuple(n*(a-l+widening) for l in lower)
    for cycle,kinds in cycle_templates(count):
        corners=tuple(map(sum,zip(*(weights[key] for key in cycle),strict=True)))
        yield *corners, "edge" in kinds, bool(kinds & {"rate_upper","rate_lower"})


def verify_minimum(card,groups,cells,radius,ratio,rates,centers,width,counts):
    counts["optima_checked"]+=1
    if card is None:
        need(not cells or any(c < -radius for chain in groups.values() for c in chain.clearances),
             "unsupported energy or incompatible closed frame bounds")
        return
    widening=Q(card["widening_mm_per_cycle"])
    g=Q(card["coordinate_J_m2"])
    need(widening>=0 and card["chains"].keys()==groups.keys(),"nonnegative widening and complete paths")
    open_edge=True
    for name,chain in groups.items():
        w=card["chains"][name]
        energy=g*(ratio if name==TARGET else 1)
        need(Q(w["energy_J_m2"])==energy,"same registered torque mapping")
        l,u=bounds_at(centers,rates,width,energy)
        x=list(map(Q,w["offsets_mm"]))
        need(max(map(abs,x))<=radius,"within axial radius")
        margin=min(c-v for c,v in zip(chain.clearances,x,strict=True))
        need(margin>=0 and Q(w["minimum_edge_clearance_mm"])==margin,"measured frame clearance")
        open_edge &= margin>0
        expected=[]
        for (a,b),n,(left,right) in zip(chain.observed,chain.spans,pairwise(x),strict=True):
            shift=(right-left)/n
            expected.append([a+shift,b+shift])
            need(l-widening<=a+shift<=b+shift<=u+widening,"every corrected strip rate enclosed")
        need(encode(expected)==encode(w["corrected_rates_mm_per_cycle"]),"exact corrected range")
    need(open_edge==card["strict"],"reported edge attainment")
    if widening==0 and open_edge:
        return
    for _,_,ref,target in cells:
        counts["energy_cells_checked"]+=1
        bands={key:target if key==TARGET else ref for key in groups}
        if any(max(u-l for l,u in zip(*bands[key],strict=True))+2*widening
               < max(b-a for a,b in chain.observed) for key,chain in groups.items()):
            continue
        constraints=[bound for key,chain in groups.items()
                     for bound in graph_constraints(chain,bands[key],radius,widening)]
        if widening>0:
            need(not viable((a,b,uses_rate) for a,b,_,uses_rate in constraints),"every smaller widening excluded")
        if not open_edge:
            need(not viable((a,b,uses_edge) for a,b,uses_edge,_ in constraints),"no strictly pre-edge minimum")


def replay_geometry(plan,prior,files,case,radius,mode,archive,counts):
    source=prior[1]
    strip=tuple(map(Q,source[1]["reinforcement_transverse_strip_mm"]))
    edge=Q(source[1]["reinforcement_front_extension_mm"])
    frames=[read_target(files[TARGET][i]) for i in plan["target_cycles"]]
    ends=(strip[0]-radius,strip[1]+radius)
    exact=[edge-max(extreme_candidates(c,*ends)) for c in frames]
    need(encode(exact)==encode(case["geometry"]["clearances_mm"]),"entire translated target strip clearance")
    steps=[b-a for a,b in pairwise(plan["target_cycles"])]
    observed=[]
    detail=case["geometry"]["intervals"]
    need(case["geometry"]["profile_rows"]==sum(len(c.positions) for c in frames),"complete target front rows")
    for row,n,(a,b) in zip(detail,steps,pairwise(frames),strict=True):
        (lo,hi),events=pair_bounds(a,b,strip,radius,mode==COMMON)
        observed.append((lo/n,hi/n))
        need(row["event_coordinates"]==events and encode(row["rate_range_mm_per_cycle"])==encode(observed[-1]),
             "exact target rate extrema")
        for growth,witness in zip((lo,hi),row["extrema"],strict=True):
            x,y=map(Q,witness["source_y_mm"])
            center=Q(witness["nominal_y_mm"])
            need(strip[0]<=center<=strip[1] and abs(x-center)<=radius and abs(y-center)<=radius
                 and (mode!=COMMON or x==y) and b.at(y)-a.at(x)==growth,"measured target extremizer")
        counts["target_interval_extrema"]+=2
    require_pre_edge=plan["target_pre_edge_cycles"]
    need(require_pre_edge==plan["target_cycles"][:5] and min(exact[:5])>0>=max(exact[5:]),
         "four pre-edge intervals and retained later observations")
    chain=Chain(tuple(observed[:4]),tuple(steps[:4]),tuple(exact[:5]))
    reference={name:tuple(literal_rows(files[name][c]) for c in cycles) for name,cycles in ROSTER.items()}
    controls=literal_geometry(reference,archive["observations"],strip,edge,radius,mode==COMMON,counts)
    return chain,controls


def audit(context,marker,doc):
    plan,prior,archive,files,_=context
    rates,centers,width,coupon_rows=read_rates(prior[1][2])
    ratio=Q(25,16)
    counts=Counter(coupon_rows=coupon_rows)
    need(all(doc[k]==v for k,v in marker.items()) and Q(doc["ratio"])==ratio,"frozen inputs and moment ratio")
    hull=support(centers,width)
    scaled=Q(doc["scaled_310_J_m2"])
    need(scaled==310*ratio and doc["scaled_310_supported"]==any(a<=scaled<=b for a,b in hull),"published control support")
    sets={}
    for name in ("all",*sorted(rates)):
        subset={k:v for k,v in rates.items() if name=="all" or k!=name}
        sets[name]=subset, cell_bands(subset,centers,width,Q(1)),cell_bands(subset,centers,width,ratio)
    need(sum(len(x) for x in doc["geometry_cases"].values())==len(plan["geometry"]),"same transverse cases")
    for r,mode in plan["geometry"]:
        panel=doc["geometry_cases"][str(r)][mode]
        old=archive["transverse_cases"][str(r)][mode]
        chain,reference=replay_geometry(plan,prior,files,panel,Q(r),mode,old,counts)
        need(panel["arms"].keys()==sets.keys(),"only registered omissions")
        for name,(tracks,one,both) in sets.items():
            group=panel["arms"][name]
            max_w=max(max(u-l for l,u in zip(*target,strict=True)) for _,_,_,target in one)
            expected=[max(Q(0),(b-a-max_w)/2) for a,b in chain.observed]
            need(Q(group["coupon_width_mm_per_cycle"])==max_w
                 and list(map(Q,group["width_only_widening_mm_per_cycle"]))==expected,"translation-invariant width bound")
            inherited=Q(old["arms"][name]["shared_energy"]["energy_J_m2"])
            locked=inherited*ratio
            need(Q(group["parent_fitted_energy_40_J_m2"])==inherited
                 and Q(group["scaled_locked_energy_50_J_m2"])==locked
                 and group["scaled_locked_energy_supported"]==any(a<=locked<=b for a,b in hull),
                 "frozen earlier fit evaluated for support only")
            need(set(group["axial_radii"])==set(map(str,plan["axial_radii_mm"])),"registered axial radii")
            for r0 in plan["axial_radii_mm"]:
                row=group["axial_radii"][str(r0)]
                radius=Q(r0)
                for i,(card,obs,n) in enumerate(zip(row["50_intervals"],chain.observed,chain.spans,strict=True)):
                    single=Chain((obs,),(n,),chain.clearances[i:i+2])
                    verify_minimum(card,{TARGET:single},one,radius,Q(1),tracks,centers,width,counts)
                verify_minimum(row["50_joint"],{TARGET:chain},one,radius,Q(1),tracks,centers,width,counts)
                verify_minimum(row["torque_squared_joint"],reference|{TARGET:chain},both,radius,ratio,tracks,centers,width,counts)
    return {"status":"PASS","study":marker["study"],"counts":dict(counts)}


if __name__=="__main__":
    args=arguments()
    context,method=bind()
    marker=admit(method,args.freeze_sha256)
    doc=recorded(marker,args.study_sha256)
    report=audit(context,marker,doc)|{"freeze_sha256":args.freeze_sha256,"study_sha256":args.study_sha256}
    print(encode(report).decode(),end="")
