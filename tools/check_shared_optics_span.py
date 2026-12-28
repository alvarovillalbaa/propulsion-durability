"""Find the minimum transverse shift span in two retained necessary relaxations."""

import argparse
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parents[1] / "successors/gfrp-shared-optics-v1"
sys.path.insert(0, str(STUDY))

from run_optics import bind, digest, encode, find_shifts, need, read


def minimum_for_bands(n, pairs, selected):
    # d[i][j] bounds s[j] - s[i] from above.
    d = [[Q(0)]*n for _ in range(n)]
    for (i, j), (lo, hi) in zip(pairs, selected, strict=True):
        d[i][j], d[j][i] = hi, -lo
    for k in range(n):
        for i in range(n):
            for j in range(n):
                d[i][j] = min(d[i][j], d[i][k]+d[k][j])
    if any(d[i][i] < 0 for i in range(n)):
        return None
    span = -min(min(row) for row in d)
    points = [min(d[i][j] for i in range(n)) for j in range(n)]
    need(max(points)-min(points) == span, "closure lower span is attained")
    center = (max(points)+min(points))/2
    return span, [v-center for v in points]


def evaluate(certificate, radius, n, limit):
    need(certificate["status"] == "passes_necessary_checks", "retained cap with shift witness")
    domains = {tuple(map(int, key.split("/"))): [tuple(map(Q, r)) for r in bands]
               for key, bands in certificate["relative_domains_mm"].items()}
    pairs = sorted(domains)
    best = None
    cases = 0
    for selected in product(*(domains[key] for key in pairs)):
        result = minimum_for_bands(n, pairs, selected)
        if result is not None and (best is None or result < best):
            best = result
        cases += 1
    need(best is not None and best[0] <= 2*radius, "admissible minimum span")
    span, shifts = best
    need(all(any(a <= shifts[j]-shifts[i] <= b for a, b in values) for (i, j), values in domains.items()),
         "accepted full domain witness")
    width = Q(1, 1000000)
    exact_state = find_shifts(domains, span/2, n, limit)[0]
    below_state = find_shifts(domains, (span-width)/2, n, limit)[0] if span >= width else "outside_domain"
    need(exact_state == "passes_necessary_checks" and below_state in ("excluded", "outside_domain"),
         "independent span-boundary check")
    return {"cap_per_mm2": Q(certificate["cap_per_mm2"]), "minimum_span_mm": span,
            "minimum_centered_radius_mm": span/2, "centered_shifts_mm": shifts,
            "band_combinations_checked": cases, "independent_exclusion_step_mm": width}


def compare(study_pin):
    path = STUDY / "results/study.json"
    need(digest(path) == study_pin, "pinned first shared-optics result")
    plan, frame, _, _, freeze = bind()
    value = read(path)
    need(value["freeze_sha256"] == digest(STUDY / "freeze.json") and read(STUDY / "freeze.json") == freeze,
         "same frozen shared-optics sources")
    n, radius = len(frame[0]), frame[4]
    results = {name: evaluate(value[name], radius, n, plan["maximum_shift_graph_nodes"])
               for name in ("passing_relaxation_cap", "comparison")
               if value[name] is not None and value[name]["status"] == "passes_necessary_checks"}
    return {"status": "PASS", "phase": "post_capture_necessary_shift_span", "study_sha256": study_pin,
            "models": results}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--study-sha256", required=True)
    print(encode(compare(cli.parse_args().study_sha256)).decode(), end="")
