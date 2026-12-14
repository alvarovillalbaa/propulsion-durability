"""Certify GFRP shape mismatch after removing arbitrary stationary axial distortion."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-front-coupling-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-front-coupling-verification.json"
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results/study.json"

sys.path.insert(0,str(PARENT))
import run_coupling as parent
from run_coupling import admit, claim, crop, digest, encoded, load, read, require
from coupling import phase_ticks
from fit import linear, model, simplex


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["coupling_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"] and receipt["gitless"] and
            receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "verified shared-clock baseline")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,want in paths.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,"confined exact archive inputs")
    settings,old,science,frames,_,_,method = parent.bind()
    require(load(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"] and
            digest(parent.RESULT) == receipt["study_sha256"], "same frozen coupling comparison")
    files = ("README.md","protocol.json","run_static_bias.py","audit_static_bias.py")
    freeze = {"study":plan["study"],"source_sha256":paths,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,settings,old,science,frames,load(parent.RESULT),freeze


def interpolate(rows,ticks,fraction):
    i = bisect_right(ticks,fraction)-1
    if fraction == ticks[i]:
        return rows[i]
    w = (fraction-ticks[i])/(ticks[i+1]-ticks[i])
    return tuple(a+w*(b-a) for a,b in zip(rows[i],rows[i+1],strict=True))


def time_table(old,frames,profile_values):
    by_node = {}
    phases = {}
    count = len(profile_values)//2
    for phase,(first,last) in old["phases"].items():
        left,right = phase_ticks(frames,first,last)
        nodes = [(phase,t) for t in sorted(set(left+right))]
        for key in nodes:
            a = interpolate(profile_values[first:last],left,key[1])
            b = interpolate(profile_values[count+first:count+last],right,key[1])
            by_node[key] = tuple(y-x for x,y in zip(a,b,strict=True))
        phases[phase] = nodes
    return phases,by_node


def variables(count):
    return ("error",*(f"{kind}_{i}" for i in range(1,count) for kind in ("ap","an","bp","bn")))


def constraint(first,second,index,positions,table):
    u = positions[index]
    coeff = {"error":Q(-2)}
    for i,sign in ((first,1),(second,-1)):
        if i:
            coeff.update({f"ap_{i}":Q(-sign),f"an_{i}":Q(sign),f"bp_{i}":-sign*u,f"bn_{i}":sign*u})
    return {"row_id":f"{first}:{second}:{index}","coefficients":coeff,"bound":table[second][index]-table[first][index]}


def corrections(point,count):
    return [(Q(0),Q(0)),*((point[f"ap_{i}"]-point[f"an_{i}"],point[f"bp_{i}"]-point[f"bn_{i}"]) for i in range(1,count))]


def ranges(positions,table,affines,convert):
    corrected = [[] for _ in table]
    for source,dest,(offset,tilt) in zip(table,corrected,affines,strict=True):
        a,b = convert(offset),convert(tilt)
        dest.extend(convert(d)-a-b*u for d,u in zip(source,positions,strict=True))
    by_pair = {}
    largest = 0
    for k,column in enumerate(zip(*corrected,strict=True)):
        i = max(range(len(column)),key=column.__getitem__)
        j = min(range(len(column)),key=column.__getitem__)
        width = column[i]-column[j]
        largest = max(largest,width)
        if i != j and ((i,j) not in by_pair or width > by_pair[i,j][0]):
            by_pair[i,j] = width,k
    return largest,by_pair


def solve(settings,positions,rows,nodes):
    table = [rows[key] for key in nodes]
    roster = variables(len(nodes))
    objective = {"error":Q(-1)}
    working = {}

    def add(i,j,k):
        row = constraint(i,j,k,positions,table)
        working[row["row_id"]] = row

    for i in range(1,len(nodes)):
        for j in (0,len(positions)-1):
            add(0,i,j)
            add(i,0,j)
    approx_p = list(map(float,positions))
    approx_t = [tuple(map(float,row)) for row in table]
    refused = 0
    for step in range(settings["max_constraint_updates"]+1):
        active = list(working.values())
        for proposal in settings["proposal_settings"]:
            try:
                basis = linear.propose(simplex,active,roster,objective,*proposal,settings["max_pivots"])
                point,dual = linear.reconstruct(model,roster,active,objective,basis)
            except (ArithmeticError,AssertionError,ValueError):
                refused += 1
            else:
                break
        else:
            raise ValueError("could not reconstruct a rational registration basis")
        affines = corrections(point,len(nodes))
        _,probes = ranges(approx_p,approx_t,affines,float)
        candidates = []
        for (i,j),(width,k) in sorted(probes.items(),key=lambda entry: (-entry[1][0],entry[0])):
            if width <= 2*float(point["error"])+1e-10:
                break
            row = constraint(i,j,k,positions,table)
            if sum(v*point[n] for n,v in row["coefficients"].items()) > row["bound"]:
                candidates.append((i,j,k))
        if not candidates:
            largest,full = ranges(positions,table,affines,Q)
            if largest <= 2*point["error"]:
                return {"nodes":nodes,"point":point,"dual":[[r["row_id"],r["weight"]] for r in dual],
                        "residual_mm":point["error"],"attained_residual_mm":largest/2,"updates":step,
                        "constraints_in_final_subset":len(working),"refused_bases":refused}
            candidates = [(i,j,k) for (i,j),(width,k) in sorted(full.items(),key=lambda entry: (-entry[1][0],entry[0]))
                          if width>2*point["error"]]
        for i,j,k in candidates[:8]:
            add(i,j,k)
    raise ValueError("full-grid stationary bias cut generation exceeded its budget")


def build(plan,settings,old,science,frames,prior,marker):
    catalogue = admit(science)
    profiles = [read(catalogue[old["specimens"][number]][cycle],False) for number,cycle,_ in frames]
    origin,span = Q(settings["tilt_origin_mm"]),Q(settings["tilt_report_baseline_mm"])
    windows = {}
    for name,bounds in old["shape_windows_mm"].items():
        local = [crop(p,*map(Q,bounds)) for p in profiles]
        knots = sorted({z for p in local for z in p.positions})
        positions = [(z-origin)/span for z in knots]
        values = [tuple(p.at(z) for z in knots) for p in local]
        phases,rows = time_table(old,frames,values)
        windows[name] = {"transverse_union_knots":len(knots),"scopes":{}}
        for scope in plan["static_registration_scopes"]:
            if scope == "shared":
                pinned = [(phase,Q(t)) for phase,t in plan["shared_pinned_pair"]]
                witness = [key for path in phases.values() for key in path]
            else:
                pinned = [(scope,Q(0)),(scope,Q(1))]
                witness = phases[scope]
            lower = solve(settings,positions,rows,pinned)
            upper = solve(settings,positions,rows,witness)
            a,b = lower["residual_mm"],upper["residual_mm"]
            require(a <= b and (scope != "shared" or a==b), "ordered bounds and exact shared phase-transition optimum")
            item = {"pinned_lower_fit":lower,"equal_phase_upper_fit":upper,"optimal_residual_mm_bounds":[a,b],
                    "minimum_necessary_per_frame_axial_error_mm":a/2,"status":"exact" if a==b else "enclosed"}
            if scope != "shared":
                item["prior_affine_only_minimum_mm"] = Q(prior["windows"][name][scope]["certified_upper_mm"])
            windows[name]["scopes"][scope] = item
    return marker | {"frames":frames,"windows":windows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    options = cli.parse_args()
    *inputs,method = bind()
    if options.action == "seal":
        require(not RESULT.parent.exists(), "fresh GFRP stationary bias study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == options.freeze_sha256, "pinned GFRP stationary bias method")
    marker = {"study":method["study"],"freeze_sha256":options.freeze_sha256}
    attempt = RESULT.with_name("first-attempt.json")
    if options.action == "capture":
        RESULT.parent.mkdir()
        claim(attempt,marker)
        claim(RESULT,build(*inputs,marker))
        print(digest(RESULT))
        return
    require(load(attempt) == marker and digest(RESULT) == options.study_sha256, "pinned GFRP stationary bias result")
    if options.action == "replay":
        require(encoded(build(*inputs,marker)) == RESULT.read_bytes(), "byte-identical stationary bias replay")
        print(digest(RESULT))
    else:
        from audit_static_bias import audit
        sys.stdout.buffer.write(encoded(audit(*inputs,load(RESULT),marker) | {"study_sha256":digest(RESULT)}))


if __name__ == "__main__":
    main()
