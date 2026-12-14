"""Enclose coupon-transfer discrepancy at a different benchmark load."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("gfrp-transverse-robustness-v1.0.1")))
import run_edge_corrected as parent
from run_edge_corrected import claim, digest, encode, need, read
from drive import at, clip, envelope_cells
from offsets import least_offsets
from run_robust import COMMON, ROSTER, donor_sets, geometry
from shared import Chain, minimum_on_cell

PARENT_RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-transverse-robustness-verification.json"
FRONT_RECEIPT = OWNER / "docs/results/2026/11-25/benchmark-crack-front-verification.json"
FRONT_ROOT = HERE.with_name("benchmark-crack-front-v1")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md","protocol.json","run_transfer.py","audit_transfer.py","tests/test_transfer.py")
TARGET = "DEM_02"


def bind():
    plan=read(HERE/"protocol.json")
    need(digest(PARENT_RECEIPT)==plan["parent_receipt_sha256"]
         and digest(FRONT_RECEIPT)==plan["front_receipt_sha256"],"pinned geometry and benchmark receipts")
    receipt=read(PARENT_RECEIPT)
    need(receipt["status"]=="PASS" and all(digest(OWNER/f)==h for f,h in receipt["files_sha256"].items()),
         "same transverse evidence")
    frame_receipt=read(FRONT_RECEIPT)
    need(frame_receipt["status"]=="PASS" and digest(FRONT_ROOT/"freeze.json")==frame_receipt["freeze_sha256"]
         and digest(FRONT_ROOT/"results/study.json")==frame_receipt["study_sha256"],"same observed fronts")
    need(all(digest(FRONT_ROOT/name)==h for name,h in read(FRONT_ROOT/"freeze.json")["files_sha256"].items()),
         "frozen raw-front method")
    prior,method=parent.bind()
    archived=parent.recorded(parent.admit(method,receipt["freeze_sha256"]),receipt["study_sha256"])
    reader=parent.original.parent.parent.parent.original.spatial.parent.fronts
    files=reader.bind(read(FRONT_ROOT/"protocol.json"))
    need(sorted(files[TARGET])==plan["target_cycles"] and plan["target_specimen"]==TARGET
         and plan["target_moment_N_m"]==50 and plan["reference_moment_N_m"]==40,"registered loading and image roster")
    freeze={"study":plan["study"],"parent_study_sha256":receipt["study_sha256"],
            "benchmark_study_sha256":frame_receipt["study_sha256"],"files_sha256":{p:digest(HERE/p) for p in METHOD}}
    return (plan,prior,archived,files,reader),freeze


def resolved_cells(cells, ratio):
    """A base coordinate mapped to one or two supported coupon bands."""
    if ratio==1:
        for a,b,lo,hi in cells:
            yield a,b,{"reference":(lo,hi),"target":(lo,hi)}
        return
    for (a,b,lo,hi),(c,d,p,q) in product(cells,repeat=2):
        start,stop=max(a,c/ratio),min(b,d/ratio)
        if start>stop:
            continue
        def interval(line,left,right,scale):
            if left==right:
                return line
            return tuple(at(line,(g*scale-left)/(right-left)) for g in (start,stop))
        yield start,stop,{"reference":(interval(lo,a,b,1),interval(hi,a,b,1)),
                          "target":(interval(p,c,d,ratio),interval(q,c,d,ratio))}


def constraints(chain, lower, upper, radius):
    caps=[min(radius,c) for c in chain.clearances]
    a=[n*x for n,(x,_) in zip(chain.spans,chain.observed,strict=True)]
    b=[n*y for n,(_,y) in zip(chain.spans,chain.observed,strict=True)]
    paths=list(combinations(range(len(caps)),2))
    width=max(hi-lo for lo,hi in chain.observed)
    forward=max(-(sum(a[i:j])+radius+caps[j])/sum(chain.spans[i:j]) for i,j in paths)
    backward=max((sum(b[i:j])-radius-caps[i])/sum(chain.spans[i:j]) for i,j in paths)
    return [tuple((l-u+width)/2 for l,u in zip(lower,upper,strict=True)),
            tuple(l+forward for l in lower),tuple(backward-u for u in upper)]


def candidate(groups,bands,radius,widening,t,energy,ratio):
    result={}
    for name,chain in groups.items():
        axis="target" if name==TARGET else "reference"
        bound=[at(s,t) for s in bands[axis]]
        low=[n*(bound[0]-a-widening) for n,(a,b) in zip(chain.spans,chain.observed,strict=True)]
        high=[n*(bound[1]-b+widening) for n,(a,b) in zip(chain.spans,chain.observed,strict=True)]
        offsets=least_offsets(radius,low,high)
        remaining=[c-x for c,x in zip(chain.clearances,offsets,strict=True)]
        corrected=[(a+(y-x)/n,b+(y-x)/n) for (a,b),n,(x,y) in zip(
            chain.observed,chain.spans,pairwise(offsets),strict=True)]
        need(min(remaining)>=0 and max(map(abs,offsets))<=radius
             and all(bound[0]-widening<=a<=b<=bound[1]+widening for a,b in corrected),"closed optimal witness")
        result[name]={"offsets_mm":offsets,"corrected_rates_mm_per_cycle":corrected,
                      "minimum_edge_clearance_mm":min(remaining),"energy_J_m2":energy*(ratio if name==TARGET else 1)}
    return {"widening_mm_per_cycle":widening,"coordinate_J_m2":energy,
            "strict":all(r["minimum_edge_clearance_mm"]>0 for r in result.values()),"chains":result}


def minimize(groups,cells,radius,ratio):
    if any(c < -radius for chain in groups.values() for c in chain.clearances):
        return None
    best=None
    for a,b,bands in cells:
        lines={(Q(0),Q(0))}
        for key,chain in groups.items():
            lines.update(constraints(chain,*bands["target" if key==TARGET else "reference"],radius))
        widen=minimum_on_cell((Q(0),Q(1)),lines)
        if best is not None and widen>best[0]:
            continue
        options=(Q(0),Q(1))
        for left,right in lines:
            options=clip(options,(left-widen,right-widen))
        lo,hi=options
        for t in sorted({lo,(lo+hi)/2,hi}):
            card=candidate(groups,bands,radius,widen,t,at((a,b),t),ratio)
            rank=(widen,not card["strict"],card["coordinate_J_m2"])
            if best is None or rank<best[:3]:
                best=(*rank,card)
    return None if best is None else best[-1]


def geometry_case(context,radius,mode):
    plan,prior,archived,files,reader=context
    bridge=prior[1][1]
    edge=Q(bridge["reinforcement_front_extension_mm"])
    strip=tuple(map(Q,bridge["reinforcement_transverse_strip_mm"]))
    cycles=plan["target_cycles"]
    profiles=[reader.read(files[TARGET][c],True) for c in cycles]
    full, details=geometry(profiles,strip,edge,radius,mode,tuple(b-a for a,b in pairwise(cycles)))
    count=sum(c>0 for c in full.clearances[:5])
    need(count==5 and all(c<=0 for c in full.clearances[5:]),"same pre-edge versus later roster")
    need(cycles[:5]==plan["target_pre_edge_cycles"],"registered pre-edge subset")
    chain=Chain(full.observed[:4],full.spans[:4],full.clearances[:5])
    archived_geometry=archived["transverse_cases"][str(radius)][mode]
    controls={}
    for name, c in archived_geometry["observations"].items():
        spans=tuple(b-a for a,b in pairwise(ROSTER[name]))
        controls[name]=Chain(tuple(tuple(map(Q,r["rate_range_mm_per_cycle"])) for r in c["intervals"]),
                             spans,tuple(map(Q,c["clearances_mm"])))
    observed={"clearances_mm":full.clearances,"intervals":details,"profile_rows":sum(len(x.positions) for x in profiles)}
    return full,chain,controls,observed,archived_geometry


def compute(context,marker):
    plan,prior,_,_,_=context
    source=prior[1][2]
    ratio=Q(plan["target_moment_N_m"],plan["reference_moment_N_m"])**2
    bands={}
    for label,tracks in donor_sets(source["rates"]):
        cells=list(envelope_cells(source["centers"],tracks,source["width"]))
        bands[label]=(cells,list(resolved_cells(cells,Q(1))),list(resolved_cells(cells,ratio)))
    results={}
    for radius,mode in plan["geometry"]:
        full,chain,control,observed,archive=geometry_case(context,Q(radius),mode)
        group=results.setdefault(str(radius),{})[mode]={"geometry":observed,"arms":{}}
        for name,(raw,solo,joint) in bands.items():
            widths=[(max(y-x for x,y in zip(lo,hi,strict=True))) for _,_,lo,hi in raw]
            max_width=max(widths)
            width_only=[max(Q(0),(b-a-max_width)/2) for a,b in chain.observed]
            fit=archive["arms"][name]["shared_energy"]
            lock=Q(fit["energy_J_m2"])*ratio
            rows={}
            group["arms"][name]={"coupon_width_mm_per_cycle":max_width,"width_only_widening_mm_per_cycle":width_only,
                 "parent_fitted_energy_40_J_m2":fit["energy_J_m2"],"scaled_locked_energy_50_J_m2":lock,
                 "scaled_locked_energy_supported":any(a<=lock<=b for a,b,_,_ in raw),"axial_radii":rows}
            for value in plan["axial_radii_mm"]:
                axial=Q(value)
                independent=[minimize({TARGET:Chain((obs,),(n,),chain.clearances[i:i+2])},solo,axial,Q(1))
                             for i,(obs,n) in enumerate(zip(chain.observed,chain.spans,strict=True))]
                rows[str(value)]={"50_intervals":independent,"50_joint":minimize({TARGET:chain},solo,axial,Q(1)),
                                  "torque_squared_joint":minimize(control|{TARGET:chain},joint,axial,ratio)}
    scaled=Q(prior[1][1]["reported_unreinforced_G_J_m2"])*ratio
    return marker|{"ratio":ratio,"scaled_310_J_m2":scaled,"scaled_310_supported":any(
        a<=scaled<=b for a,b,_,_ in bands["all"][0]),"geometry_cases":results}


def admit(freeze,pin):
    need(digest(FREEZE)==pin and read(FREEZE)==freeze,"externally pinned load transfer method")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def recorded(marker,pin):
    path=OUT/"study.json"
    need(read(OUT/"first-attempt.json")==marker and digest(path)==pin,"externally pinned load transfer outcome")
    return read(path)


def arguments(actions=False):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=not actions)
    cli.add_argument("--study-sha256",required=not actions)
    if actions:
        cli.add_argument("action",choices=("seal","capture","replay"))
    return cli.parse_args()


def main():
    args=arguments(actions=True)
    context,freeze=bind()
    if args.action=="seal":
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    marker=admit(freeze,args.freeze_sha256)
    if args.action=="capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",marker)
        claim(OUT/"study.json",compute(context,marker))
    else:
        need(encode(recorded(marker,args.study_sha256))==encode(compute(context,marker)),
             "byte-identical load transfer replay")
    print(digest(OUT/"study.json"))


if __name__=="__main__":
    main()
