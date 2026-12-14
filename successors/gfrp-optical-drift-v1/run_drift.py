"""Bound third-derivative optical drift after removing quadratic contrast effects."""

import argparse
from fractions import Fraction as Q
from functools import cache
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-optical-shift-kernel-v1")
RECEIPT = OWNER/"docs/results/2026/12-02/gfrp-optical-shift-kernel-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
sys.path.insert(0, str(PARENT))
import run_kernel as kernel
from run_kernel import claim, digest, encode, need, optics, pair_key, read


def bind():
    plan = read(HERE/"protocol.json")
    pin = plan["kernel_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned translated-kernel receipt")
    proof = read(RECEIPT)
    inherited, frame, _, _, _, method = kernel.bind()
    path = PARENT/"results/study.json"
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["byte_identical_replay"]
         and all(digest(OWNER/p) == h for p, h in proof["files_sha256"].items())
         and digest(path) == proof["study_sha256"] and digest(PARENT/"freeze.json") == proof["freeze_sha256"]
         and read(PARENT/"freeze.json") == method, "same audited continuous kernel source")
    witness = read(optics.RECEIPT)["post_capture_witness_refinement"]
    need(witness["status"] == "PASS", "full-strip independent-image witness")
    files = ("protocol.json", "README.md", "run_drift.py", "audit_drift.py", "tests/test_drift.py")
    freeze = {"study": plan["study"], "kernel_receipt_sha256": pin,
              "files_sha256": {p: digest(HERE/p) for p in files}}
    return plan | {"tangent_steps_per_knot": inherited["tangent_steps_per_knot"]}, frame, read(path), witness, freeze


def coefficient(xs, elapsed, cycle_unit):
    # Integral of the nonnegative third-order Peano kernel.
    area = sum(w*x**3 for x, w in zip(xs, optics.divided_weights(xs), strict=True))/6
    need(area > 0 and elapsed > 0, "positive drift response")
    return area*Q(elapsed, cycle_unit)


def endpoints(low, high, count, evaluate):
    first, last = evaluate(low), evaluate(high)
    if first["status"] == "passes_necessary_checks":
        return {"lower": first, "upper": first, "probes": []}
    probes = []
    if first["status"] == "excluded" and last["status"] == "passes_necessary_checks":
        for _ in range(count):
            point = (low+high)/2
            check = evaluate(point)
            status = check["status"]
            probes.append([point, status])
            if status == "excluded":
                low, first = point, check
            elif status == "passes_necessary_checks":
                high, last = point, check
            else:
                break
    return {"lower": first, "upper": last, "probes": probes}


def evaluate(plan, frame, old, witness, mark):
    frames, cycles, strip, core, radius, width, error, _ = frame
    n = len(frames)
    unit = plan["drift_cycle_unit"]
    pairs = list(combinations(range(n), 2))
    allowed = {(i, j): (cycles[j]-cycles[i])*width+4*error for i, j in pairs}
    selected = {k: [tuple(map(Q, xs)) for xs in old["selected_mm"][pair_key(*k)] if len(xs) == 4] for k in pairs}
    traces = {}
    zero_shift = Q(0), (), ()
    for (i, j), supports in selected.items():
        records = []
        for xs in supports:
            need(core[0] <= xs[0] < xs[-1] <= core[1], "inherited four-point support")
            scale = coefficient(xs, cycles[j]-cycles[i], unit)
            values = kernel.trace(plan, (frames[i], frames[j]), xs, radius)
            _, contrast, _ = next(v for v in values if v[0] == 0)
            zero_shift = max(zero_shift, ((abs(contrast)-allowed[i, j])/scale, (i, j), xs))
            records.append((values, scale))
        traces[i, j] = records
    need(zero_shift[0] > 0 and sum(map(len, selected.values())) == 159, "full quadratic-invariant support roster")

    @cache
    def at(cap, drift):
        bands = {}
        for k, records in traces.items():
            domain = [(-2*radius, 2*radius)]
            for samples, weight in records:
                domain = optics.intersection(domain, optics.allowed_segments(samples, cap, allowed[k]+drift*weight))
                if not domain:
                    break
            bands[k] = domain
        state, shifts, searched = optics.find_shifts(bands, radius, n, plan["maximum_shift_graph_nodes"])
        return {"stationary_cap_per_mm2": cap, "drift_per_mm2_per_1000_cycles": drift, "status": state,
                "shifts_mm": shifts, "graph_nodes": searched,
                "relative_domains_mm": {pair_key(*k): v for k, v in bands.items()}}

    divisions = plan["bisections"]
    stationary = endpoints(Q(0), Q(plan["stationary_cap_ceiling_per_mm2"]), divisions, lambda cap: at(cap, Q(0)))
    k0 = Q(old["last_excluded_cap"]["cap_per_mm2"])
    rates = []
    for factor in map(Q, plan["fixed_cap_factors_of_predecessor_exclusion"]):
        fixed = factor*k0
        rates.append({"relative_stationary_cap": factor,
                      **endpoints(Q(0), zero_shift[0], divisions, lambda d: at(fixed, d))})
        print(f"Checked drift at stationary cap {float(fixed):.9f}", file=sys.stderr, flush=True)
    slope = {pair_key(i, j): 2*Q(witness["pair_half_derivative_span_per_mm2"][pair_key(i, j)])*unit/(cycles[j]-cycles[i])
             for i, j in pairs}
    achievable = max(slope.values())
    return mark | {"cycles": cycles, "quadratic_invariant_supports": 159, "certificates": rates,
                   "stationary_with_free_quadratics": stationary,
                   "zero_shift_necessary_drift_per_mm2_per_1000_cycles": zero_shift[0],
                   "zero_shift_binding_pair": zero_shift[1], "zero_shift_binding_support_mm": zero_shift[2],
                   "independent_image_witness": {"stationary_cap_per_mm2": 0, "strip_mm": strip,
                       "candidate": witness["shift_candidate"], "pair_rates": slope,
                       "maximum_rate_per_mm2_per_1000_cycles": achievable}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, frame, old, witness, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh temporal drift study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned drift method")
    mark = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, output = OUT/"first-attempt.json", OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, mark)
    else:
        need(read(first) == mark and digest(output) == args.study_sha256, "pinned first drift study")
    if args.action == "audit":
        from audit_drift import audit
        checked = audit(plan, frame, old, witness, mark, read(output))
        sys.stdout.buffer.write(encode(checked | {"study_sha256": args.study_sha256}))
        return
    result = evaluate(plan, frame, old, witness, mark)
    if args.action == "capture":
        claim(output, result)
    else:
        need(output.read_bytes() == encode(result), "byte-identical temporal drift result")
    print(digest(output))


if __name__ == "__main__":
    main()
