"""Transfer a sparse crack-front forecast between demonstrator load programs."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

from clock import bounded_power, combine, mean, origin_cycle, profile_at

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FORECAST = HERE.with_name("crack-front-forecast-v1")
SOURCE = HERE.with_name("benchmark-crack-front-v1")
SPARSE = HERE.with_name("crack-front-sparse-forecast-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/crack-front-cadence-verification.json"
FROZEN = ("README.md", "protocol.json", "clock.py", "run.py", "tests/test_clock.py")
ARMS = ("persistence", "raw_spatial", "raw_uniform", "scaled_spatial", "scaled_uniform")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["cadence_receipt_sha256"], "accepted cadence receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS", "accepted cadence study")
    for name, expected in receipt["artifacts_sha256"].items():
        require(digest(OWNER / name) == expected, f"preserved predecessor {name}")
    frozen = load(SPARSE / "freeze.json")
    for name in ("protocol.json", "sparse.py"):
        require(digest(SPARSE / name) == frozen["files_sha256"][name], f"frozen sparse {name}")
    sparse = load(SPARSE / "protocol.json")
    freeze = FORECAST / "freeze.json"
    require(digest(freeze) == sparse["forecast_freeze_sha256"], "pinned source method")
    for name, expected in load(freeze)["files_sha256"].items():
        require(digest(FORECAST / name) == expected, f"frozen forecast {name}")
    design = load(FORECAST / "protocol.json")
    require(plan["dataset_doi"] == sparse["dataset_doi"] == design["dataset_doi"], "same published source")
    return sparse, design


def read_profiles(design):
    sys.path.insert(0, str(FORECAST))
    try:
        producer = runpy.run_path(str(FORECAST / "run.py"))
    finally:
        sys.path.pop(0)
    earlier = producer["inputs"](design)
    sys.path.insert(0, str(SOURCE))
    try:
        import fronts
        import checks
    finally:
        sys.path.pop(0)
    all_data, count = producer["profiles"](design, earlier, fronts, checks)
    return all_data, count, fronts, checks


def signed_mean(grid, values):
    return sum((u + v) * (b - a) / 2
               for a, b, u, v in zip(grid, grid[1:], values, values[1:])) / (grid[-1] - grid[0])


def score(initial, projections, truth, sites, readings, correct, scale, fronts, checks):
    # Query coordinates supply integration knots. No query extension enters a forecast.
    curves = {p.curve for terms in (initial, *projections.values()) for p, _ in terms}
    curves.add(truth.curve)
    grid = sorted(set(sites).union(*(curve.positions for curve in curves)))
    values = {curve: checks.interpolate(curve, grid) for curve in curves}
    base = combine(initial, grid, values)
    positions = [grid.index(site) for site in sites]
    offsets = tuple(y - base[i] for i, y in zip(positions, readings, strict=True))
    correction = [correct(sites, offsets, x) for x in grid]
    restored = [v + c for v, c in zip(base, correction, strict=True)]
    require([restored[i] for i in positions] == list(readings), "all three issue readings honored")
    candidates = {"persistence": restored}
    displacement = {}
    for name, terms in projections.items():
        advance = mean(terms) - mean(initial)
        propagated = combine(terms, grid, values)
        growth = [p - q for p, q in zip(propagated, base, strict=True)]
        require(min(growth) >= 0 and signed_mean(grid, growth) == advance,
                "ordered donor growth and exact equal-mean arms")
        candidates[f"{name}_spatial"] = [p + c for p, c in zip(propagated, correction, strict=True)]
        candidates[f"{name}_uniform"] = [v + advance for v in restored]
        displacement[name] = advance
    observed = values[truth.curve]
    results = {}
    for name, predicted in candidates.items():
        residual = [a - b for a, b in zip(predicted, observed, strict=True)]
        row = fronts.errors(grid, residual, scale, fronts.absolute_area)
        checks.check_errors(grid, residual, row, scale)
        row["signed_leading_error_mm"] = max(predicted) - max(observed)
        results[name] = row
    return results, displacement, (len(grid) - 1) * len(candidates)


def compare_pairs(target, donor, factor, sites, correct, scale, fronts, checks):
    cycles = [p.cycle for p in donor]
    centers = [p.curve.at(sites[1]) for p in donor]
    require(len(donor) >= 2 and all(a < b for a, b in zip(centers, centers[1:])),
            "invertible lower-load donor center clock")
    rows = []
    for before, after in combinations(target, 2):
        elapsed = after.cycle - before.cycle
        readings = tuple(before.curve.at(y) for y in sites)
        require(elapsed > 0 and list(readings) == checks.interpolate(before.curve, sites),
                "causal issue probes and positive cycle horizon")
        row = {"issue_cycle": before.cycle, "query_cycle": after.cycle, "elapsed_cycles": elapsed}
        rows.append(row)
        if not centers[0] <= readings[1] <= centers[-1]:
            row["status"] = "issue_center_outside_donor"
            continue
        issue = origin_cycle(cycles, centers, readings[1])
        raw = issue + elapsed
        lo, hi = (issue + f * elapsed for f in factor)
        row.update(donor_issue_cycle=issue, donor_raw_query_cycle=raw,
                   donor_scaled_query_bracket_cycles=[lo, hi])
        if max(raw, hi) > cycles[-1]:
            row["status"] = "query_outside_donor"
            continue
        at = lambda t: profile_at(donor, cycles, t)
        middle = (lo + hi) / 2
        results, advance, checked = score(at(issue), {"raw": at(raw), "scaled": at(middle)}, after,
                                          sites, readings, correct, scale, fronts, checks)
        # With ordered profiles, the average absolute difference equals the difference of means.
        radius = max(mean(at(middle)) - mean(at(lo)), mean(at(hi)) - mean(at(middle)))
        require(radius >= 0, "nonnegative clock numerical enclosure")
        row.update(status="scored", readings_mm=readings, scores=results, mean_advance_mm=advance,
                   clock_width_MAE_radius_mm=radius, verified_area_segments=checked)
    return rows


def delta(a, b, radius=Q(0)):
    return [a[0] - b[1] - radius, a[1] - b[0] + radius]


def average(intervals):
    return [sum(p[i] for p in intervals) / len(intervals) for i in range(2)]


def summary(rows):
    require(rows, "scored episodes for comparison")
    metrics = {arm: average([r["scores"][arm]["width_MAE_mm"] for r in rows]) for arm in ARMS}
    contrasts = {name: [] for name in ("scaled_minus_raw_spatial", "raw_spatial_minus_uniform",
                                      "scaled_spatial_minus_uniform")}
    for r in rows:
        s = {arm: row["width_MAE_mm"] for arm, row in r["scores"].items()}
        radius = r["clock_width_MAE_radius_mm"]
        contrasts["scaled_minus_raw_spatial"].append(delta(s["scaled_spatial"], s["raw_spatial"], radius))
        contrasts["raw_spatial_minus_uniform"].append(delta(s["raw_spatial"], s["raw_uniform"]))
        contrasts["scaled_spatial_minus_uniform"].append(delta(s["scaled_spatial"], s["scaled_uniform"], 2 * radius))
    summary = {k: {"mean_mm": average(v), "lower": sum(hi < 0 for _, hi in v),
                   "higher": sum(lo > 0 for lo, _ in v), "unresolved": sum(lo <= 0 <= hi for lo, hi in v)}
               for k, v in contrasts.items()}
    return {"roles": len(rows), "width_MAE_mm": metrics, "contrasts": summary}


def study(plan, sparse, design, pin):
    all_data, decoded, fronts, checks = read_profiles(design)
    correct = runpy.run_path(str(SPARSE / "sparse.py"))["interpolate_readings"]
    a, b = map(Q, design["transverse_span_mm"])
    sites = tuple(a + Q(f) * (b - a) for f in sparse["probe_fractions"])
    require(len(sites) == 3 and sites[1] == (a + b) / 2, "inherited three sites and center")
    target = all_data[plan["target"]["specimen"]]
    require(len(target) == 8 and target[-1].cycle < plan["target"]["last_cycle"], "fixed target schedule")
    result = {}
    counts = {"coordinate_rows": decoded, "candidate_roles": 0, "scored_roles": 0,
              "verified_area_segments": 0}
    factors, support = {}, []
    for name, card in plan["donors"].items():
        ratio = Q(plan["target"]["moment_Nm"], card["moment_Nm"])
        factors[name] = bounded_power(ratio, 2 * Q(plan["material_exponent"]), plan["clock_factor_scale"])
        donor = [p for p in all_data[name] if p.cycle <= card["last_low_load_cycle"]]
        require(len(donor) == 4, "published lower-load optical roster")
        rows = compare_pairs(target, donor, factors[name], sites, correct, design["area_ticks_per_square_mm"],
                             fronts, checks)
        scored = [r for r in rows if r["status"] == "scored"]
        support.append({(r["issue_cycle"], r["query_cycle"]) for r in scored})
        counts["candidate_roles"] += len(rows)
        counts["scored_roles"] += len(scored)
        counts["verified_area_segments"] += sum(r["verified_area_segments"] for r in scored)
        result[name] = {"cases": rows, "donor_low_load_cycles": [p.cycle for p in donor],
                        "donor_supported_summary": summary(scored)}
    shared = set.intersection(*support)
    pooled = []
    for v in result.values():
        kept = [r for r in v["cases"] if (r["issue_cycle"], r["query_cycle"]) in shared]
        v["common_support_summary"] = summary(kept)
        pooled.extend(kept)
    counts["common_target_pairs"] = len(shared)
    counts["common_forecast_roles"] = len(pooled)
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "clock_factor_brackets": factors, "counts": counts, "donors": result,
            "common_target_pairs": sorted(shared), "common_support": summary(pooled)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    sparse, design = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_clock_transfer": True,
               "files_sha256": {f: digest(HERE / f) for f in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as out:
            out.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external pin and unchanged clock transfer")
    directory = HERE / "results"
    capture = args.action == "capture"
    if capture:
        directory.mkdir()
    attempt = encoded({"freeze_sha256": pin, "exclusive": True})
    first = directory / "first-attempt.json"
    if capture:
        with first.open("xb") as out:
            out.write(attempt)
    else:
        require(first.read_bytes() == attempt, "unaltered first attempt")
    result = study(plan, sparse, design, pin)
    body = encoded(result)
    report = directory / "study.json"
    if capture:
        with report.open("xb") as out:
            out.write(body)
    else:
        require(report.read_bytes() == body, "byte-identical clock transfer")
    print(json.dumps({"status": "PASS", "counts": result["counts"], "study_sha256": digest(report)}))


if __name__ == "__main__":
    main()
