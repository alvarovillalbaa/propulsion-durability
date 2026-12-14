"""Capture or replay the spatial crack-front benchmark."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import json

from checks import check_comparison, check_geometry, reread
from fronts import HERE, bind, compare, crop, digest, encoded, geometry, load, read, require


def preference(flat, shifted):
    if shifted[1] < flat[0]:
        return "shifted_lower"
    if flat[1] < shifted[0]:
        return "flat_lower"
    if flat[0] == flat[1] == shifted[0] == shifted[1]:
        return "exact_tie"
    return "enclosures_overlap"


def calculate(plan, pin):
    cohort = bind(plan)
    low, high = map(Q, plan["transverse_span_mm"])
    probes = list(map(Q, plan["probe_fractions"]))
    require(probes == [Q(1, 4), Q(1, 2), Q(3, 4)], "frozen crossing-free probe positions")
    center = (low + high) / 2
    scale = plan["integral_ticks_per_mm2"]
    curves = {}
    counts = Counter()
    snapshots = []
    comparisons = []
    for specimen, cases in cohort.items():
        for cycle, path in sorted(cases.items()):
            header = specimen == "DEM_02"
            raw = read(path, header)
            second = reread(path, header)
            require(raw == second, "two complete coordinate decodes")
            trimmed = crop(raw, low, high)
            metrics = geometry(trimmed, probes)
            check_geometry(second, trimmed, probes, metrics)
            counts["snapshots"] += 1
            counts["source_rows"] += len(raw.positions)
            counts["source_rows_inside_span"] += sum(low <= y <= high for y in raw.positions)
            curves[specimen, cycle] = trimmed
            snapshots.append({"specimen": specimen, "cycle": cycle,
                              "source_file": str(path.relative_to(HERE)), "source_rows": len(raw.positions),
                              "observed_span_mm": [raw.positions[0], raw.positions[-1]], **metrics})
    require(counts["source_rows"] == plan["expected_source_rows"], "complete data row universe")

    def comparison(kind, donor, goal):
        earlier, now = curves[donor], curves[goal]
        record = compare(earlier, now, center, scale)
        check_comparison(earlier, now, center, scale, record)
        counts["comparison_cases"] += 1
        counts["integrated_and_rechecked_error_pieces"] += 2 * (record["breakpoints"] - 1)
        flat, shifted = record["flat"], record["shifted"]
        return {"kind": kind, "donor": donor, "target": goal,
                "target_minus_donor_cycles": goal[1] - donor[1], **record,
                "width_MAE_direction": preference(flat["width_MAE_mm"], shifted["width_MAE_mm"]),
                "maximum_error_direction": preference([flat["maximum_error_mm"]] * 2,
                                                      [shifted["maximum_error_mm"]] * 2)}

    for name, rows in cohort.items():
        cycles = sorted(rows)
        comparisons += [comparison("within_specimen", (name, a), (name, b))
                        for a, b in zip(cycles, cycles[1:])]
    a, b = "DEM_03", "DEM_04"
    for u, v in zip(sorted(cohort[a]), sorted(cohort[b]), strict=True):
        comparisons.append(comparison("between_repeats", (a, u), (b, v)))
        comparisons.append(comparison("between_repeats", (b, v), (a, u)))
    summary = {}
    for kind in ("within_specimen", "between_repeats"):
        selected = [row for row in comparisons if row["kind"] == kind]
        summary[kind] = {k: dict(Counter(row[k] for row in selected))
                         for k in ("width_MAE_direction", "maximum_error_direction")}
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "acquisition_sha256": plan["acquisition_sha256"], "dataset_doi": plan["dataset_doi"],
            "transverse_span_mm": plan["transverse_span_mm"], "counts": dict(counts),
            "snapshots": snapshots, "comparisons": comparisons, "summary": summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "replay"))
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    pin = args.freeze_sha256
    plan = load(HERE / "protocol.json")
    freeze = load(HERE / "freeze.json")
    require(pin == digest(HERE / "freeze.json") and freeze["version"] == plan["version"]
            and freeze["before_first_calculation"], "externally pinned geometry experiment")
    for name, expected in freeze["files_sha256"].items():
        require(digest(HERE / name) == expected, f"frozen file {name}")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as f:
            f.write(encoded({"exclusive": True, "freeze_sha256": pin}))
    result = calculate(plan, pin)
    body = encoded(result)
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as f:
            f.write(body)
    else:
        require(dest.read_bytes() == body, "identical scientific replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin,
                      "study_sha256": digest(dest), "counts": result["counts"]}))


if __name__ == "__main__":
    main()
