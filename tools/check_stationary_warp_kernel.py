"""Extend fixed-shift sparse LP duals to arbitrary bounded third derivatives."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parents[1] / "successors/gfrp-stationary-warp-v1"
sys.path.insert(0, str(STUDY))

from run_stationary_warp import bind, digest, encode, lattice, need, read
from audit_stationary_warp import chord, verify_dual

DEPTH = 8


def kernel(terms, x):
    return sum(w*max(Q(0), y-x)**2 for y, w in terms)/2


def variation(terms):
    xs = [x for x, _ in terms]
    points = set(xs)
    for a, b in pairwise(xs):
        x, y = (-sum(w*max(Q(0), z-t) for z, w in terms) for t in (a, b))
        if x*y < 0:
            points.add(a+(b-a)*x/(x-y))
    values = [kernel(terms, x) for x in sorted(points)]
    return sum(abs(a-b) for a, b in pairwise(values))


def integrate_abs(control, span, budget):
    p, q, r = control
    mean = (p+q+r)/3
    if not budget or min(control) >= 0 or max(control) <= 0:
        return span*abs(mean), span*sum(map(abs, control))/3
    a, b = (p+q)/2, (q+r)/2
    mid = (a+b)/2
    x, y = integrate_abs((p, a, mid), span/2, budget-1)
    u, v = integrate_abs((mid, b, r), span/2, budget-1)
    return x+u, y+v


def integrated_kernel(terms):
    xs = [x for x, _ in terms]
    values = [kernel(terms, x) for x in xs]
    lower = upper = Q(0)
    for (a, b), (p, r) in zip(pairwise(xs), pairwise(values), strict=True):
        q = 2*kernel(terms, (a+b)/2)-(p+r)/2
        lo, hi = integrate_abs((p, q, r), b-a, DEPTH)
        lower += lo
        upper += hi
    need(abs(sum(w*x**3 for x, w in terms))/6 <= upper, "certified integrated kernel enclosure")
    return lower, upper


def compute(data, shifts, case, cap, raw_slopes):
    frames, cycles, strip, width, error, _, _ = data
    verify_dual(data, shifts, case, cap)
    terms = [defaultdict(Q) for _ in frames]
    affine = [[Q(0), Q(0)] for _ in frames]
    numerator = total = Q(0)
    a, b = strip
    for key, raw in case["dual"]:
        if key.startswith("cap:"):
            continue
        weight = Q(raw)
        i, j, x, sign = key.split(":")
        i, j, x, sign = int(i), int(j), Q(x), int(sign)
        total += weight
        numerator -= weight*(2*error+((cycles[j]-cycles[i])*width if sign == 1 else 0))
        t = (x-a)/(b-a)
        for k, side in ((i, -1), (j, 1)):
            s = shifts[k]
            coef = weight*sign*side
            affine[k][0] += coef*(1-t)
            affine[k][1] += coef*t
            p, q, value = frames[k].at(a+s), frames[k].at(b+s), frames[k].at(x+s)
            numerator += coef*(value-chord(x, a, b, (p, q)))
            for position, w in ((x+s, coef), (a+s, -coef*(1-t)), (b+s, -coef*t)):
                terms[k][position] += w
    need(total == 1 and not any(v for row in affine for v in row), "normalization and independent affine cancellation")
    aggregate = defaultdict(Q)
    observed_lipschitz = kernel_lipschitz = Q(0)
    for k, row in enumerate(terms):
        items = sorted((x, w) for x, w in row.items() if w)
        need(all(sum(w*x**n for x, w in items) == 0 for n in (0, 1)), "frame kernel has constant tails")
        observed_lipschitz += raw_slopes[k]*sum(abs(w) for _, w in items)
        kernel_lipschitz += variation(items)
        for x, w in items:
            aggregate[x] += w
    combined = sorted((x, w) for x, w in aggregate.items() if w)
    need(all(sum(w*x**n for x, w in combined) == 0 for n in range(3)), "global axial quadratics cancel")
    lo, hi = integrated_kernel(combined)
    excess = numerator-cap*hi
    slope = observed_lipschitz+cap*kernel_lipschitz
    neighborhood = excess/(2*slope) if excess > 0 and slope else Q(0)
    return {"tested_cap_per_mm2": cap, "required_contrast_mm": numerator, "kernel_integral_mm3": [lo, hi],
            "arbitrary_warp_excess_lower_mm": max(Q(0), excess),
            "arbitrary_warp_cap_floor_per_mm2": max(Q(0), numerator/hi) if hi else None,
            "excludes_unbounded_warp": hi == 0 and numerator > 0,
            "certified_shift_neighborhood_mm": neighborhood, "nonzero_kernel_positions": len(combined),
            "observed_lipschitz": observed_lipschitz, "kernel_translation_lipschitz_mm2": kernel_lipschitz}


def compare(study_pin):
    path = STUDY / "results/study.json"
    need(digest(path) == study_pin, "pinned first stationary warp outcome")
    plan, frame, _, span, method = bind()
    value = read(path)
    need(value["freeze_sha256"] == digest(STUDY / "freeze.json") and read(STUDY / "freeze.json") == method,
         "same frozen stationary warp method")
    data = lattice(plan, frame, span)
    slopes = [max(abs(f.at(b)-f.at(a))/(b-a) for a, b in pairwise(f.positions)) for f in data[0]]
    outcomes = {}
    for template in value["templates"]:
        shifts = list(map(Q, template["shifts_mm"]))
        cases = []
        for case in template["cases"]:
            if case["status"] == "excluded_spline_family":
                cases.append(compute(data, shifts, case, Q(case["cap_per_mm2"]), slopes))
        outcomes[template["template"]] = cases
    return {"status": "PASS", "phase": "post_capture_arbitrary_warp_exclusion", "study_sha256": study_pin,
            "kernel_subdivision_depth": DEPTH, "templates": outcomes}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--study-sha256", required=True)
    print(encode(compare(cli.parse_args().study_sha256)).decode(), end="")
