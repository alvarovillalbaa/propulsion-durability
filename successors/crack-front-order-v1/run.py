"""Capture or replay spatial crack-front order certificates."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

from order import local_witness, scalar_radius, translation_certificate, width_above


HERE = Path(__file__).resolve().parent
FROZEN = ("README.md", "protocol.json", "order.py", "run.py", "tests/test_order.py")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, default=str) + "\n").encode()


def inputs(plan):
    parent = HERE.parent / plan["parent"]
    freeze = parent / "freeze.json"
    record = parent / "results/study.json"
    require(digest(freeze) == plan["parent_freeze_sha256"] and digest(record) == plan["parent_result_sha256"],
            "frozen source protocol and accepted geometry result")
    for name in ("fronts.py", "checks.py", "protocol.json"):
        require(digest(parent / name) == load(freeze)["files_sha256"][name], f"frozen source reader {name}")
    source_plan = load(parent / "protocol.json")
    require(all(source_plan[key] == plan[key] for key in ("dataset_doi", "transverse_span_mm")),
            "same DOI and comparison width")
    return parent, source_plan


def analyze(curves, references, cycles, allowances, scale, geo, interpolate):
    grid = sorted({position for curve in curves for position in curve.positions})
    readings = [interpolate(curve, grid) for curve in references]
    pair_rows = []
    edges = []
    for i, j in combinations(range(len(cycles)), 2):
        points = sorted(set(curves[i].positions) | set(curves[j].positions))
        differences = [curves[i].at(x) - curves[j].at(x) for x in points]
        peak = max(differences)
        x = points[differences.index(peak)]
        reference = [old - new for old, new in zip(readings[i], readings[j], strict=True)]
        require(peak == max(reference) and peak == reference[grid.index(x)],
                "independent global-mesh maximum and attaining point")
        row = {"earlier_cycle": cycles[i], "later_cycle": cycles[j], "largest_axial_drop_mm": peak,
               "at_transverse_mm": x, "pairwise_interpolation_knots": len(points)}
        if j == i + 1:
            edges.append(peak)
            row["retreat_width_mm"] = {str(e): width_above(points, differences, 2 * e, scale) for e in allowances}
        pair_rows.append(row)

    critical = max(pair_rows, key=lambda row: row["largest_axial_drop_mm"])
    local = max(Q(0), critical["largest_axial_drop_mm"]) / 2
    # The lower-envelope values at the union knots define an affine witness between them.
    witness = local_witness(readings, local)
    checks = 0
    for i, (reading, row) in enumerate(zip(readings, witness, strict=True)):
        require(all(abs(a - b) <= local for a, b in zip(reading, row, strict=True)), "local witness inside image bands")
        if i:
            require(all(a <= b for a, b in zip(witness[i - 1], row, strict=True)), "ordered local witness")
        checks += len(row)

    rigid, offsets, (start, end) = translation_certificate(edges)
    chain_lower = max(Q(0), *(sum(edges[i:j]) for i, j in combinations(range(len(cycles)), 2)))
    require(sum(edges[start:end]) == chain_lower == 2 * rigid >= 2 * local, "attaining chain lower bound")
    require(all(abs(value) <= rigid for value in offsets), "translation radii")
    for i, j in combinations(range(len(cycles)), 2):
        require(all(a + offsets[i] <= b + offsets[j] for a, b in zip(readings[i], readings[j], strict=True)),
                "translated order on all pairs")
    geometry = [geo(curve, (Q(1, 4), Q(1, 2), Q(3, 4))) for curve in curves]
    scalars = {"center": scalar_radius([x["probe_extensions_mm"][1] for x in geometry]),
               "leading": scalar_radius([x["leading_mm"] for x in geometry]),
               "width_mean": scalar_radius([x["width_mean_mm"] for x in geometry])}
    require(all(0 <= value <= local for value in scalars.values()), "scalar monotonicity follows spatial order")
    return {
        "cycles": cycles, "union_knots": len(grid), "local_witness_values_verified": checks,
        "local_axial_radius_mm": local, "critical_pair": critical,
        "translation_radius_mm": rigid,
        "translation_critical_chain_cycles": cycles[start:end + 1], "translation_offsets_mm": offsets,
        "scalar_radii_mm": scalars, "pairs": pair_rows,
    }


def calculate(plan, pin):
    parent, source_plan = inputs(plan)
    sys.path.insert(0, str(parent))
    from checks import interpolate, reread
    from fronts import bind, crop, geometry, read

    source_count = 0
    specimens = {}
    for specimen, checkpoints in sorted(bind(source_plan).items()):
        curves, references, cycles = [], [], []
        for cycle, path in sorted(checkpoints.items()):
            raw = read(path, specimen == "DEM_02")
            checked = reread(path, specimen == "DEM_02")
            require(raw == checked, "independent Decimal decoder agrees")
            source_count += len(raw.positions)
            curves.append(crop(raw, *map(Q, plan["transverse_span_mm"])))
            references.append(checked)
            cycles.append(cycle)
        specimens[specimen] = analyze(curves, references, cycles, list(map(Q, plan["allowance_mm"])),
                                      plan["width_ticks_per_mm"], geometry, interpolate)
    require(source_count == source_plan["expected_source_rows"], "complete source rows")
    return {"version": plan["version"], "freeze_sha256": pin, "dataset_doi": plan["dataset_doi"],
            "source_rows": source_count, "specimens": specimens}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_order_calculation": True,
               "files_sha256": {name: digest(HERE / name) for name in FROZEN}}
    if args.action == "freeze":
        inputs(plan)
        with freeze.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external pin and frozen local files")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    result = encoded(calculate(plan, pin))
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(result)
    else:
        require(result == dest.read_bytes(), "byte-identical replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
