"""Verify translated profiles, interval chord extrema and paired histories."""

from bisect import bisect_left,bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache

from audit_history import archive,at
from audit_static_bias import archive_table,check_fit
from run_transverse import parent,require


class Recheck:
    def __init__(self,profiles,indices,domain):
        self.domain = domain
        self.curves = [(profiles[i],profiles[j]) for i,j in indices]
        self.knots = [tuple(sorted(set(a[0])|set(b[0]))) for a,b in self.curves]

    def change(self,axis,y):
        first,last = self.curves[axis]
        return at(last,y)-at(first,y)

    def chord(self,axis,triple,shift):
        a,b,c = triple
        first,inner,last = [self.change(axis,y+shift) for y in triple]
        return inner-((c-b)*first+(b-a)*last)/(c-a)

    @lru_cache(maxsize=16384)
    def interval(self,triple,axis,limits):
        lower,upper = limits
        knots = self.knots[axis]
        deltas = {lower,upper}
        for y in triple:
            a,b = bisect_right(knots,y+lower),bisect_left(knots,y+upper)
            deltas.update(z-y for z in knots[a:b])
        vals = [self.chord(axis,triple,d) for d in deltas]
        return min(vals),max(vals)

    def triple(self,raw):
        a,b,c = tuple(map(Q,raw))
        require(self.domain[0]<=a<b<c<=self.domain[1],"nondegenerate support entirely inside the registered strip")
        return a,b,c

    def witness(self,row,cap,counts):
        shifts = tuple(map(Q,row["shifts_mm"]))
        require(len(shifts)==2 and all(abs(v)<=cap for v in shifts),"attaining shift pair within the registered halfwidth")
        a,b = self.domain
        grid = {a,b}
        for delta,knots in zip(shifts,self.knots,strict=True):
            lo,hi = bisect_right(knots,a+delta),bisect_left(knots,b+delta)
            grid.update(y-delta for y in knots[lo:hi])
        require(len(grid)==row["spatial_knots"],"complete shifted transition witness grid")
        slope,intercept,error = (Q(row[k]) for k in ("tilt_mm_per_mm","offset_mm","fit_residual_mm"))
        full = max(abs(self.change(1,z+shifts[1])-self.change(0,z+shifts[0])-intercept-slope*z) for z in grid)
        t = self.triple(row["support_ordinates_mm"])
        require(full==error and abs(self.chord(1,t,shifts[1])-self.chord(0,t,shifts[0]))==2*error,
                "independently attained shift witness and three-point support")
        counts["transition_witness_knots"] += len(grid)
        return shifts,error

    def leaf(self,code,cap,data):
        limits = [(-cap,cap),(-cap,cap)]
        for bit in code:
            widths = [b-a for a,b in limits]
            axis = 0 if widths[0]>=widths[1] else 1
            a,b = limits[axis]
            mid = (a+b)/2
            limits[axis] = (a,mid) if bit=="0" else (mid,b)
        support = self.triple(data["support_ordinates_mm"])
        left,right = [self.interval(support,i,domain) for i,domain in enumerate(limits)]
        result = max(Q(0),left[0]-right[1],right[0]-left[1])/2
        require(result==Q(data["lower_mm"]),"exact rectangular chord lower bound")
        return result


def shifted_history(profiles,frames,old,settings,domain,shifts,record,counts):
    curves = [(tuple(y-shifts[frame[0]] for y in row[0]),row[1]) for row,frame in zip(profiles,frames,strict=True)]
    a,b = domain
    spatial = sorted({a,b}|{y for profile in curves for y in profile[0] if a<y<b})
    require(len(spatial)==record["spatial_knots"],"full shifted history spatial union")
    origin,span = Q(settings["tilt_origin_mm"]),Q(settings["tilt_report_baseline_mm"])
    phases,values = archive_table(old,frames,curves,spatial)
    nodes = [node for phase in old["phases"] for node in phases[phase]]
    return check_fit(record["fit"],nodes,values,[(y-origin)/span for y in spatial],counts)


def audit(plan,settings,old,science,frames,prior,saved,marker):
    source = parent.first.parent.run_retiming.prior.BENCHMARK
    found,profiles,raw_rows = archive(source,old)
    require(all(saved[k]==v for k,v in marker.items()) and found==frames==saved["frames"],"same independently read specimen roster")
    transition = []
    for spec in (0,1):
        ids = [i for i,f in enumerate(frames) if f[0]==spec]
        transition.append([ids[old["phases"]["40_Nm"][1]-1],ids[old["phases"]["60_Nm"][0]]])
    require(transition==saved["transition_frame_indices"],"same endpoint pairs across the load transition")
    require(saved["windows"].keys()==old["shape_windows_mm"].keys(),"registered transverse strips")
    counts = Counter()
    summary = {}
    for window,arms in saved["windows"].items():
        require(set(arms)==set(plan["transverse_shift_halfwidths_mm"]),"all registered shift halfwidths")
        domain = tuple(map(Q,old["shape_windows_mm"][window]))
        audit_case = Recheck(profiles,transition,domain)
        base = Q(prior["windows"][window]["scopes"]["shared"]["optimal_residual_mm_bounds"][0])
        for key,row in arms.items():
            cap = Q(key)
            witness,upper = audit_case.witness(row["witness"],cap,counts)
            leaves = row["leaves"]
            codes = sorted(leaves)
            require(codes and all(set(c)<={"0","1"} for c in codes) and all(not b.startswith(a) for a,b in zip(codes,codes[1:])) and
                    sum(Q(1,2**len(c)) for c in codes)==1, "complete nonoverlapping shift rectangle cover")
            require(row["cells_examined"]==2*len(codes)-1<=plan["maximum_shift_cells"],"preserved rectangle count and budget")
            lower = min(audit_case.leaf(code,cap,record) for code,record in leaves.items())
            require([lower,upper]==list(map(Q,row["transition_affine_residual_mm_bounds"])) and lower<=upper,"same bounded transition minimum")
            status = "within_tolerance" if upper-lower<=Q(plan["transition_tolerance_mm"]) else "budget_limited"
            require(row["status"]==status,"same transition cover resolution")
            if cap:
                r = shifted_history(profiles,frames,old,settings,domain,witness,row["equal_phase_history_witness"],counts)
                bound = min(base,r)
            else:
                require(row["equal_phase_history_witness"] is None and lower==upper==2*base,"same inherited zero-shift optimum")
                bound = base
            require([lower/2,bound]==list(map(Q,row["history_residual_mm_bounds"])) and lower/2<=bound and
                    Q(row["minimum_necessary_per_frame_axial_error_mm"])==lower/4,"verified clock-independent axial allowance")
            counts["shift_rectangles_checked"] += len(codes)
            counts["cases"] += 1
            summary.setdefault(window,{})[key] = {"history_bounds_mm":[lower/2,bound],"transition_status":status}
    return {"status":"PASS","source_rows":raw_rows,"counts":dict(counts),"summary":summary}
