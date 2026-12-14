"""Certify GFRP transition and history bounds under stable transverse shifts."""

import argparse
from bisect import bisect_left,bisect_right
from fractions import Fraction as Q
from functools import lru_cache
from heapq import heappop,heappush
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-front-stationary-bias-v1.1")
RECEIPT = OWNER / "docs/results/2026/12-04/gfrp-front-stationary-bias-verification.json"
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results/study.json"

sys.path.insert(0,str(PARENT))
import run_bias_audit as parent
from fronts import Curve
from run_history import shared_minimum, width_lines
from run_static_bias import admit, claim, crop, digest, encoded, load, read, require, solve, time_table


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["stationary_bias_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"] and receipt["gitless"] and
            receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "verified stationary bias baseline")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,want in paths.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,"confined exact front inputs")
    inputs,_,method = parent.bind()
    require(load(parent.FREEZE)==method and digest(parent.FREEZE)==receipt["freeze_sha256"] and
            digest(parent.RESULT)==receipt["study_sha256"],"same certified stationary distortion outcome")
    _,settings,old,science,frames,_ = inputs
    files = ("README.md","protocol.json","run_transverse.py","audit_transverse.py")
    freeze = {"study":plan["study"], "source_sha256":paths,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,settings,old,science,frames,load(parent.RESULT),freeze


def difference(early,late,a,b):
    ordinates = sorted({a,b}|{y for profile in (early,late) for y in profile.positions if a<y<b})
    return Curve(tuple(ordinates),tuple(late.at(y)-early.at(y) for y in ordinates))


def translated_knots(curve,shift,lo,hi):
    a = bisect_right(curve.positions,lo+shift)
    b = bisect_left(curve.positions,hi+shift)
    return {y-shift for y in curve.positions[a:b]}


def chord(curve,triple,shift):
    a,b,c = triple
    w = (b-a)/(c-a)
    return curve.at(b+shift)-(1-w)*curve.at(a+shift)-w*curve.at(c+shift)


def slope_fit(change,domain,shifts):
    a,b = domain
    first,second = change
    s,t = shifts
    ordinates = sorted({a,b}|translated_knots(first,s,a,b)|translated_knots(second,t,a,b))
    data = [(y,second.at(y+t)-first.at(y+s)) for y in ordinates]
    tilt,error,_ = shared_minimum(width_lines(data,"transition"))
    flat = [(y,x-tilt*y) for y,x in data]
    lo,hi = min(x for _,x in flat),max(x for _,x in flat)
    offset = (hi+lo)/2
    require((hi-lo)/2==error,"exact transition fit at every shifted knot")
    low,high = ([y for y,x in flat if x==v] for v in (lo,hi))
    supports = [(same[0],y,same[-1]) for same,opposite in ((high,low),(low,high)) for y in opposite if same[0]<y<same[-1]]
    require(supports,"alternating stationary transition support exists")
    triple = min(supports)
    require(abs(chord(second,triple,t)-chord(first,triple,s))==2*error,"matching three-point dual lower")
    return {"shifts_mm":shifts,"fit_residual_mm":error,"tilt_mm_per_mm":tilt,"offset_mm":offset,
            "support_ordinates_mm":triple,"spatial_knots":len(ordinates)}


class ShiftCover:
    def __init__(self,plan,domain,change,cap):
        self.plan,self.domain,self.change,self.cap = plan,domain,change,cap

        @lru_cache(maxsize=256)
        def support_curve(triple,side):
            curve = change[side]
            deltas = sorted({-cap,cap}|{x-y for y in triple for x in curve.positions[
                bisect_right(curve.positions,y-cap):bisect_left(curve.positions,y+cap)]})
            return Curve(tuple(deltas),tuple(chord(curve,triple,d) for d in deltas))

        @lru_cache(maxsize=8192)
        def span(triple,side,interval):
            curve = support_curve(triple,side)
            a,b = interval
            samples = [curve.at(a),curve.at(b),*curve.extension[bisect_right(curve.positions,a):bisect_left(curve.positions,b)]]
            return min(samples),max(samples)

        @lru_cache(maxsize=1024)
        def witness(shifts):
            return slope_fit(change,domain,shifts)

        self.span,self.witness = span,witness

    def lower(self,triple,cell):
        a,b = self.span(triple,0,cell[0])
        c,d = self.span(triple,1,cell[1])
        return max(Q(0),c-b,a-d)/2

    def solve(self,seed):
        cap = self.cap
        starts = sorted(set(product((-cap,cap),repeat=2)) | {(Q(0),Q(0)),seed})
        witnesses = [self.witness(s) for s in starts]
        best = min(witnesses,key=lambda row:(row["fit_residual_mm"],row["shifts_mm"]))
        probes = {row["support_ordinates_mm"] for row in witnesses}
        cell = ((-cap,cap),)*2

        def bound(code,box):
            low,trip = max((self.lower(t,box),t) for t in probes)
            return low,code,box,trip

        pending = [bound("",cell)]
        tolerance = Q(self.plan["transition_tolerance_mm"])
        splits = 0
        while best["fit_residual_mm"]-pending[0][0] > tolerance and 2*splits+3 <= self.plan["maximum_shift_cells"]:
            previous,code,box,_ = heappop(pending)
            current = bound(code,box)
            if current[0] > previous:
                heappush(pending,current)
                continue
            axis = int(box[0][1]-box[0][0] < box[1][1]-box[1][0])
            a,b = box[axis]
            mid = (a+b)/2
            if splits % self.plan["centre_fit_every_splits"] == 0:
                newer = self.witness(tuple((x+y)/2 for x,y in box))
                if newer["fit_residual_mm"] < best["fit_residual_mm"]:
                    best = newer
                trip = newer["support_ordinates_mm"]
                probes.add(trip)
            for suffix,part in (("0",(a,mid)),("1",(mid,b))):
                child = (part,box[1]) if axis==0 else (box[0],part)
                heappush(pending,bound(code+suffix,child))
            splits += 1
        low,high = pending[0][0],best["fit_residual_mm"]
        require(low <= high,"ordered global shift bounds")
        return {"transition_affine_residual_mm_bounds":[low,high], "witness":best,"cells_examined":2*splits+1,
                "status":"within_tolerance" if high-low<=tolerance else "budget_limited",
                "leaves":{code:{"lower_mm":value,"support_ordinates_mm":trip} for value,code,_,trip in pending}}


def history_fit(settings,old,frames,profiles,domain,shifts):
    shifted = []
    for (specimen,_,_),p in zip(frames,profiles,strict=True):
        curve = Curve(tuple(y-shifts[specimen] for y in p.positions),p.extension)
        shifted.append(crop(curve,*domain))
    ordinates = sorted({y for p in shifted for y in p.positions})
    origin,span = Q(settings["tilt_origin_mm"]),Q(settings["tilt_report_baseline_mm"])
    phases,rows = time_table(old,frames,[tuple(p.at(y) for y in ordinates) for p in shifted])
    nodes = [node for phase in old["phases"] for node in phases[phase]]
    return {"spatial_knots":len(ordinates),"fit":solve(settings,[(y-origin)/span for y in ordinates],rows,nodes)}


def build(plan,settings,old,science,frames,prior,marker):
    catalogue = admit(science)
    profiles = [read(catalogue[old["specimens"][number]][cycle],False) for number,cycle,_ in frames]
    low_phase,high_phase = tuple(old["phases"])
    require((low_phase,high_phase)==("40_Nm","60_Nm"),"same load transition")
    count = len(profiles)//2
    decisive = [(old["phases"][low_phase][1]-1+i*count,old["phases"][high_phase][0]+i*count) for i in (0,1)]
    widest = max(map(Q,plan["transverse_shift_halfwidths_mm"]))
    windows = {}
    for name,bounds in old["shape_windows_mm"].items():
        a,b = map(Q,bounds)
        domain = a,b
        change = [difference(profiles[i],profiles[j],a-widest,b+widest) for i,j in decisive]
        registered = plan["preflight_shift_candidates_mm"][name]
        base = Q(prior["windows"][name]["scopes"]["shared"]["optimal_residual_mm_bounds"][0])
        rows = {}
        for halfwidth in plan["transverse_shift_halfwidths_mm"]:
            cap = Q(halfwidth)
            seed = tuple(map(Q,registered.get(halfwidth,("0","0"))))
            require(all(abs(v)<=cap for v in seed),"shift proposal within the tested interval")
            covered = ShiftCover(plan,domain,change,cap).solve(seed)
            low,high = covered["transition_affine_residual_mm_bounds"]
            shifts = covered["witness"]["shifts_mm"]
            if cap:
                full = history_fit(settings,old,frames,profiles,domain,shifts)
                history_hi = min(base,full["fit"]["residual_mm"])
            else:
                require(low==high==2*base,"zero-shift transition reproduces the previous phase bound")
                full,history_hi = None,base
            require(low/2<=history_hi,"ordered full-history bounds")
            rows[halfwidth] = covered | {"equal_phase_history_witness":full,"history_residual_mm_bounds":[low/2,history_hi],
                                          "minimum_necessary_per_frame_axial_error_mm":low/4}
        windows[name] = rows
    return marker | {"frames":frames,"transition_frame_indices":decisive,"windows":windows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        require(not RESULT.parent.exists(), "fresh transverse stability study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE)==method and digest(FREEZE)==args.freeze_sha256,"pinned GFRP transverse method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    attempt = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(attempt,marker)
        claim(RESULT,build(*inputs,marker))
        print(digest(RESULT))
        return
    require(load(attempt)==marker and digest(RESULT)==args.study_sha256,"pinned GFRP transverse result")
    if args.action == "replay":
        require(encoded(build(*inputs,marker))==RESULT.read_bytes(),"byte-identical transverse stability replay")
        print(digest(RESULT))
    else:
        from audit_transverse import audit
        sys.stdout.buffer.write(encoded(audit(*inputs,load(RESULT),marker) | {"study_sha256":digest(RESULT)}))


if __name__ == "__main__":
    main()
