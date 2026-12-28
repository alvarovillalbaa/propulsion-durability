"""Fit one stationary axial spline to the five DEM_02 frames."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
OPTICS = HERE.with_name("gfrp-shared-optics-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-shared-optics-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_stationary_warp.py", "audit_stationary_warp.py", "tests/test_stationary_warp.py")

sys.path.insert(0, str(OPTICS))
import run_optics as parent
from run_optics import claim, digest, encode, need, read
from run_scale import kernel as lp_kernel

OBJECTIVE = {"excess": Q(-1)}
EXCESS_ORIGIN = Q(1)


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["optics_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned shared-optics receipt")
    receipt = read(RECEIPT)
    span = receipt["post_capture_necessary_shift_span"]
    need(receipt["status"] == receipt["independent_audit"]["status"] == span["status"] == "PASS"
         and receipt["byte_identical_replay"]
         and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items())
         and digest(OWNER / span["script"]) == span["script_sha256"], "verified shared-optics sources")
    path = OPTICS / "results/study.json"
    need(digest(path) == receipt["study_sha256"] == span["study_sha256"]
         and digest(OPTICS / "freeze.json") == receipt["freeze_sha256"], "pinned shared-optics outcome")
    _, frame, _, reference, method = parent.bind()
    need(read(OPTICS / "freeze.json") == method, "same shared-optics method")
    freeze = {"study": plan["study"], "optics_receipt_sha256": pin,
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, frame, reference, span, freeze


def lattice(plan, frame, span):
    frames, cycles, strip, _, radius, width, error, _ = frame
    r = Q(plan["shift_quantum_mm"])
    prior = list(map(Q, span["models"]["comparison"]["centered_shifts_mm"]))
    floor = list(map(Q, span["models"]["passing_relaxation_cap"]["centered_shifts_mm"]))
    templates = dict(zip(("reference_minimum_span", "reference_span_times_three", "near_floor_minimum_span"),
                         (prior, [3*s for s in prior], floor), strict=True))
    for key, values in templates.items():
        shifts = [round(x/r)*r for x in values]
        need(len(shifts) == len(frames) and all(abs(x) <= radius for x in shifts), "registered lateral shift template")
        templates[key] = shifts
    a, b = strip[0]-radius, strip[1]+radius
    dx = Q(plan["spline_spacing_mm"])
    need((b-a) % dx == 0, "registered original-coordinate spline grid")
    knots = [a+i*dx for i in range(int((b-a)/dx)+1)]
    return frames, cycles, strip, width, error, knots, templates


def basis(knots, x):
    cubes = [max(Q(0), x-k)**3/6 for k in knots]
    return [a-b for a, b in pairwise(cubes)]


class Cubic:
    def __init__(self, knots, derivatives):
        self.knots, self.jerk = knots, derivatives
        self.states = [(Q(0), Q(0), Q(0))]
        for (a, b), j in zip(pairwise(knots), derivatives, strict=True):
            v, s, c = self.states[-1]
            d = b-a
            self.states.append((v+s*d+c*d*d/2+j*d**3/6, s+c*d+j*d*d/2, c+j*d))

    def at(self, x):
        k = min(len(self.jerk)-1, bisect_right(self.knots, x)-1)
        need(k >= 0 and x <= self.knots[-1], "complete cubic support")
        v, s, c = self.states[k]
        d, j = x-self.knots[k], self.jerk[k]
        return v+s*d+c*d*d/2+j*d**3/6, s+c*d+j*d*d/2


class Candidate:
    def __init__(self, data, shifts, cap):
        self.frames, self.cycles, self.strip, self.width, self.error, self.knots, _ = data
        self.shifts, self.cap = shifts, cap
        self.pairs = tuple(combinations(range(len(shifts)), 2))
        a, b = self.strip
        self.end_heights = [(f.at(a+s), f.at(b+s)) for f, s in zip(self.frames, shifts, strict=True)]
        self.end_basis = [(basis(self.knots, a+s), basis(self.knots, b+s)) for s in shifts]
        self.grid = {}
        for i, j in self.pairs:
            x = set(self.strip)
            for k in (i, j):
                s = shifts[k]
                x.update(y-s for y in self.frames[k].positions if a < y-s < b)
                x.update(y-s for y in self.knots if a < y-s < b)
            ordered = sorted(x)
            self.grid[i, j] = [(y, self.observed(i, j, y)) for y in ordered]
        self.vars = (["excess"] + [f"j:{k}" for k in range(len(self.knots)-1)] +
                     [f"a:{i}:{side}:{sign}" for i in range(1, len(shifts)) for side in range(2) for sign in (-1, 1)])

    def t(self, y):
        a, b = self.strip
        return (y-a)/(b-a)

    def observed(self, i, j, y):
        t = self.t(y)
        result = []
        for k in (i, j):
            a, b = self.end_heights[k]
            result.append(self.frames[k].at(y+self.shifts[k])-(1-t)*a-t*b)
        return result[1]-result[0]

    def high(self, i, j):
        return (self.cycles[j]-self.cycles[i])*self.width+2*self.error

    def row(self, key):
        if key.startswith("cap:"):
            return {"row_id": key, "coefficients": {f"j:{key.split(':')[1]}": Q(1)}, "bound": Q(2)}
        i, j, q, sign = key.split(":")
        i, j, q, sign = int(i), int(j), Q(q), int(sign)
        t = self.t(q)
        cols = []
        for k in (i, j):
            a, b = self.end_basis[k]
            raw = basis(self.knots, q+self.shifts[k])
            cols.append([x-(1-t)*l-t*r for x, l, r in zip(raw, a, b, strict=True)])
        terms = [self.cap*(b-a) for a, b in zip(*cols, strict=True)]
        constant = self.observed(i, j, q)+sum(terms)
        coefficients = {"excess": Q(-1), **{f"j:{k}": -sign*v for k, v in enumerate(terms) if v}}
        for k, orientation in ((i, -1), (j, 1)):
            if not k:
                continue
            for side, weight in enumerate((1-t, t)):
                for s in (-1, 1):
                    if weight:
                        coefficients[f"a:{k}:{side}:{s}"] = sign*orientation*s*weight
        limit = self.high(i, j) if sign == 1 else 2*self.error
        return {"row_id": key, "coefficients": coefficients, "bound": limit-EXCESS_ORIGIN-sign*constant}


def witness(spec, point):
    d = [spec.cap*(point[f"j:{i}"]-1) for i in range(len(spec.knots)-1)]
    ends = [[Q(0), Q(0)]] + [[point[f"a:{i}:{k}:1"]-point[f"a:{i}:{k}:-1"] for k in (0, 1)]
                            for i in range(1, len(spec.shifts))]
    return {"third_derivative_per_mm2": d, "axial_endpoints_mm": ends}


def scan(spec, fit, depth):
    from run_smooth import subdivide
    curve = Cubic(spec.knots, fit["third_derivative_per_mm2"])
    a, b = spec.strip
    end = fit["axial_endpoints_mm"]
    affine = []
    for s, (u, v) in zip(spec.shifts, end, strict=True):
        y0, y1 = curve.at(a+s)[0]+u, curve.at(b+s)[0]+v
        affine.append((y0, (y1-y0)/(b-a)))
    result, cuts = {}, []
    for i, j in spec.pairs:
        nodes = spec.grid[i, j]
        data = []
        for x, y in nodes:
            p, dp = curve.at(x+spec.shifts[i])
            q, dq = curve.at(x+spec.shifts[j])
            alpha = affine[j][0]-affine[i][0]
            beta = affine[j][1]-affine[i][1]
            data.append((x, y+p-q+alpha+beta*(x-a), dp-dq+beta, y))
        bounds = []
        for (x, v, s, f), (z, w, t, g) in pairwise(data):
            delta = z-x
            raw_slope = (g-f)/delta
            controls = (v, v+delta*(s+raw_slope)/3, w-delta*(t+raw_slope)/3, w)
            lo, hi = min(controls), max(controls)
            if lo < -2*spec.error or hi > spec.high(i, j):
                lo, hi = subdivide(controls, depth)
            bounds.append((lo, hi, x, z))
        low = min(bounds, key=lambda row: (row[0], row[2]))
        high = max(bounds, key=lambda row: (row[1], -row[2]))
        result[f"{i}/{j}"] = {"enclosure_mm": [low[0], high[1]], "pieces": len(bounds)}
        for sign, excess, row in ((-1, -2*spec.error-low[0], low), (1, high[1]-spec.high(i, j), high)):
            if excess > 0:
                x, z = row[2:]
                cuts.extend(f"{i}:{j}:{q}:{sign}" for q in (x, (x+z)/2, z))
    return result, cuts


def optimize(plan, spec, kernels):
    model, simplex, linear = kernels
    a, b = spec.strip
    dx = Q(plan["initial_sample_spacing_mm"])
    positions = [a+i*dx for i in range(int((b-a)/dx)+1)]
    keys = [f"cap:{i}" for i in range(len(spec.knots)-1)] + [
        f"{i}:{j}:{q}:{sign}" for i, j in spec.pairs for q in positions for sign in (-1, 1)
    ]
    rows = {k: spec.row(k) for k in keys}
    rounds = []
    quantum = Q(plan["solution_quantum"])
    for _ in range(plan["maximum_constraint_rounds"]):
        records = list(rows.values())
        matrix = [[r["coefficients"].get(k, Q(0)) for k in spec.vars] for r in records]
        engine = simplex.Tableau(matrix, [r["bound"] for r in records],
                                 [OBJECTIVE.get(k, 0) for k in spec.vars], 1e-9, plan["maximum_pivots"])
        try:
            x, active, basic = engine.solve()
        except (ArithmeticError, ValueError) as e:
            return {"status": "unresolved", "rounds": rounds, "detail": str(e)}
        round_record = {"rows": len(records), "pivots": engine.pivots}
        rounds.append(round_record)
        if x[0] > float(EXCESS_ORIGIN)+1e-8:
            try:
                seed = {"active_row_ids": [records[i]["row_id"] for i in active],
                        "basic_variable_ids": [spec.vars[i] for i in basic]}
                exact, dual = linear.reconstruct(model, spec.vars, records, OBJECTIVE, seed)
                lower = exact["excess"]-EXCESS_ORIGIN
                need(lower > 0, "strict positive finite excess")
                return {"status": "excluded_spline_family", "rounds": rounds,
                        "lower_excess_mm": lower, "dual": [[r["row_id"], r["weight"]] for r in dual]}
            except (ArithmeticError, AssertionError, ValueError) as e:
                round_record["dual_refusal"] = str(e)
        point = {k: round(v/float(quantum))*quantum for k, v in zip(spec.vars, x, strict=True)}
        for k in (name for name in spec.vars if name.startswith("j:")):
            point[k] = min(Q(2), max(Q(0), point[k]))
        fit = witness(spec, point)
        extrema, cuts = scan(spec, fit, plan["residual_subdivision_depth"])
        if not cuts:
            return {"status": "attained", "rounds": rounds, "witness": fit, "continuous_pairs": extrema}
        added = sorted(set(cuts)-set(rows))
        round_record["added_point_rows"] = added
        if not added:
            return {"status": "unresolved", "rounds": rounds, "detail": "continuous enclosure remains outside tolerance"}
        rows.update((key, spec.row(key)) for key in added)
    return {"status": "unresolved", "rounds": rounds, "detail": "registered constraint-round budget"}


def evaluate(plan, data, reference, marker):
    kernels = lp_kernel()
    caps = [reference if c == "reference" else Q(c) for c in plan["derivative_caps"]]
    outcomes = []
    for name in plan["template_names"]:
        shifts = data[-1][name]
        rows = []
        for cap in caps:
            result = optimize(plan, Candidate(data, shifts, cap), kernels)
            rows.append({"cap_per_mm2": cap, **result})
            print(f"{name}, cap {float(cap):.8g}: {result['status']}", file=sys.stderr, flush=True)
            if result["status"] == "attained":
                break
        outcomes.append({"template": name, "shifts_mm": shifts, "cases": rows})
    return {**marker, "knots_mm": data[-2], "templates": outcomes}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, frame, reference, span, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh stationary warp study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == freeze, "pinned stationary warp method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(read(first) == marker and digest(result) == args.study_sha256, "pinned stationary warp capture")
    data = lattice(plan, frame, span)
    if args.action == "audit":
        from audit_stationary_warp import audit
        print(encode(audit(plan, data, reference, marker, result)).decode(), end="")
        return
    value = evaluate(plan, data, reference, marker)
    if args.action == "capture":
        claim(result, value)
    else:
        need(result.read_bytes() == encode(value), "byte-identical stationary warp replay")
    print(digest(result))


if __name__ == "__main__":
    main()
