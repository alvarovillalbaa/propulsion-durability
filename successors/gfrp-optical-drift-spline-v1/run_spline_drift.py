"""Verify exact full-strip optical corrections with bounded adjacent drift."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-optical-drift-v1")
RECEIPT = OWNER/"docs/results/2026/12-02/gfrp-optical-drift-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
sys.path[:0] = [str(PARENT), str(HERE.with_name("gfrp-stationary-warp-v1"))]
import run_drift as drift
from run_drift import claim, digest, encode, need, pair_key, read
from run_stationary_warp import Cubic
from audit_stationary_warp import CumulativeJerk
from run_smooth import subdivide


def bind():
    plan = read(HERE/"protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned optical drift proof")
    proof = read(RECEIPT)
    _, frame, _, _, method = drift.bind()
    path = PARENT/"results/study.json"
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"]
         and all(digest(OWNER/p) == h for p, h in proof["files_sha256"].items())
         and digest(path) == proof["study_sha256"] and digest(PARENT/"freeze.json") == proof["freeze_sha256"]
         and read(PARENT/"freeze.json") == method, "same verified temporal drift study")
    prior = read(path)
    parent_code = HERE.with_name("gfrp-stationary-warp-v1")
    for code, h in plan["spline_source_sha256"].items():
        need(digest(parent_code/code) == h, "pinned cubic construction and independent evaluator")
    files = ("protocol.json", "README.md", "run_spline_drift.py", "propose_spline_drift.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin,
              "extra_source_sha256": {str((parent_code/p).relative_to(OWNER)): h
                                      for p, h in plan["spline_source_sha256"].items()},
              "files_sha256": {p: digest(HERE/p) for p in files}}
    return plan, frame, prior, freeze


class Trial:
    def __init__(self, plan, frame, shifts):
        self.plan = plan
        self.frames, self.cycles, self.strip, _, radius, self.width, self.error, _ = frame
        self.shifts = shifts
        need(len(shifts) == len(self.frames) and all(abs(x) <= radius for x in shifts), "physical lateral shift domain")
        a, b = self.strip
        self.span = b-a
        dx = Q(plan["spline_step_mm"])
        need(self.span % dx == 0, "uniform registered spline grid")
        self.actual_knots = [a+i*dx for i in range(int(self.span/dx)+1)]
        self.knots = [self.normal(x) for x in self.actual_knots]
        self.pairs = tuple(combinations(range(len(self.frames)), 2))
        self.base = {}
        for i, j in self.pairs:
            nodes = set(self.actual_knots)
            for k in (i, j):
                s = shifts[k]
                nodes.update(x-s for x in self.frames[k].positions if a < x-s < b)
            self.base[i,j] = [(x, self.observed(i,j,x)) for x in sorted(nodes)]

    def normal(self, x):
        return (x-self.strip[0])/self.span

    def observed(self, i, j, x):
        return self.frames[j].at(x+self.shifts[j])-self.frames[i].at(x+self.shifts[i])

    def limits(self, i, j):
        return -2*self.error, (self.cycles[j]-self.cycles[i])*self.width+2*self.error

    def scan(self, coefficients, literal=False):
        n = len(self.frames)
        need(len(coefficients) == n-1 and all(len(row) == len(self.knots)+2 for row in coefficients),
             "one quadratic and third-derivative vector per interval")
        rate = max(max(map(abs,row[3:]))*1000/(self.span**3*(b-a))
                   for row,(a,b) in zip(coefficients, pairwise(self.cycles), strict=True))
        result, cuts = {}, []
        valid = True
        depth = self.plan["residual_subdivision_depth"]
        for i, j in self.pairs:
            c0,c1,c2,*jerk = map(sum,zip(*coefficients[i:j], strict=True))
            spline = CumulativeJerk(self.knots,jerk) if literal else Cubic(self.knots,jerk)
            lo,hi = self.limits(i,j)
            nodes = self.base[i,j]
            if literal:
                def residual(x, raw):
                    t = self.normal(x)
                    return raw-c0-c1*t-c2*t*t-spline.at(t)

                values = [residual(x,y) for x,y in nodes]
            else:
                def residual(x, raw):
                    t = self.normal(x)
                    z,dz = spline.at(t)
                    return raw-c0-c1*t-c2*t*t-z, -(c1+2*c2*t+dz)/self.span

                values = [residual(x,y) for x,y in nodes]
            minimum, maximum = None,None
            for ((a,y),(b,z)),(left,right) in zip(pairwise(nodes),pairwise(values),strict=True):
                h = b-a
                if literal:
                    u=27*residual(a+h/3,(2*y+z)/3)-8*left-right
                    v=27*residual(a+2*h/3,(y+2*z)/3)-left-8*right
                    control=(left,(2*u-v)/18,(2*v-u)/18,right)
                else:
                    va,da=left
                    vb,db=right
                    delta=z-y
                    control=(va,va+(h*da+delta)/3,vb-(h*db+delta)/3,vb)
                l,u = min(control),max(control)
                if l<lo or u>hi:
                    l,u = subdivide(control,depth)
                low=(l,a,b)
                high=(u,-a,b)
                minimum=low if minimum is None else min(minimum,low)
                maximum=high if maximum is None else max(maximum,high)
            l,a,b = minimum
            u,na,z = maximum
            result[pair_key(i,j)] = {"range_mm": [l,u], "pieces":len(nodes)-1}
            for outside,x,y in ((l<lo,a,b),(u>hi,-na,z)):
                if outside:
                    valid=False
                    cuts.extend((i,j,t) for t in (x,(x+y)/2,y))
        return {"attained": valid, "adjacent_drift_per_mm2_per_1000_cycles":rate, "pair_ranges":result}, cuts


def candidates(plan, frame, prior):
    a = frame[-1]["pair_witness_then_second_shift"]
    witness = prior["certificates"][0]["upper"]["shifts_mm"]
    need(witness is not None, "passing necessary pure-drift alignment")
    q=Q(plan["shift_quantum_mm"])
    b = [round(Q(x)/q)*q for x in witness]
    return [("archived", a), ("necessary_shift", b)]


def result(plan, frame, prior, proposed, mark, literal=False):
    rows = []
    upper = Q(prior["independent_image_witness"]["maximum_rate_per_mm2_per_1000_cycles"])
    for (name, shifts), arm in zip(candidates(plan,frame,prior),proposed,strict=True):
        need(name == arm["name"] and shifts == list(map(Q,arm["shifts_mm"])) and
             0<len(arm["proposals"])<=plan["maximum_rounds"], "same bounded constructive search")
        trial = Trial(plan,frame,shifts)
        evaluated = []
        for record in arm["proposals"]:
            if record["solver_status"] == 0:
                terms=[list(map(Q,v)) for v in record["coefficients"]]
                verified,_ = trial.scan(terms,literal)
                if verified["attained"]:
                    upper=min(upper,verified["adjacent_drift_per_mm2_per_1000_cycles"])
                evaluated.append(verified)
            else:
                evaluated.append({"attained":False,"reason":"no_solver_proposal"})
        rows.append({"name":name,"shifts_mm":shifts,"certificates": evaluated})
    floor=Q(prior["certificates"][0]["lower"]["drift_per_mm2_per_1000_cycles"])
    need(floor <= upper, "ordered pure-drift witness and all-shift exclusion")
    return mark | {"pure_drift_minimum_bracket_per_mm2_per_1000_cycles":[floor,upper],"templates":rows}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--proposal-sha256")
    args=cli.parse_args()
    plan,frame,prior,method=bind()
    if args.action=="seal":
        need(not OUT.exists(),"fresh optical drift spline study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(load_method(args.freeze_sha256)==method,"pinned constructive drift method")
    mark={"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    path,archive=OUT/"study.json",OUT/"proposals.json"
    need(read(OUT/"first-attempt.json")==mark and digest(path)==args.study_sha256 and
         digest(archive)==args.proposal_sha256,"pinned first constructive outcome")
    literal=args.action=="audit"
    value=result(plan,frame,prior,read(archive),mark,literal)
    need(path.read_bytes()==encode(value),"same complete full-strip witness bounds")
    if literal:
        pieces=sum(c["pieces"] for t in value["templates"] for v in t["certificates"] for c in v.get("pair_ranges",{}).values())
        sys.stdout.buffer.write(encode({"status":"PASS","study_sha256":args.study_sha256,
                                       "continuous_pieces_checked":pieces,
                                       "attaining_proposals":sum(v["attained"] for t in value["templates"] for v in t["certificates"])}))
    else:
        print(args.study_sha256)


def load_method(pin):
    need(digest(FREEZE)==pin,"pinned method digest")
    return read(FREEZE)


if __name__=="__main__":
    main()
