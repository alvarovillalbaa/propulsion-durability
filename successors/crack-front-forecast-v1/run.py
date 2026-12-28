"""Capture or replay next-checkpoint forecasts on the matched GFRP archive."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from predict import Profile, predictions, require


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "benchmark-crack-front-v1"
ORDER = HERE.parent / "crack-front-order-v1"
FROZEN = ("README.md", "protocol.json", "run.py", "predict.py", "tests/test_predict.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, default=str) + "\n").encode()


def inputs(plan):
    for stem, path in (("benchmark", SOURCE), ("order", ORDER)):
        require(digest(path / "freeze.json") == plan[f"{stem}_freeze_sha256"]
                and digest(path / "results/study.json") == plan[f"{stem}_result_sha256"], "accepted independent evidence")
    pin = load(SOURCE / "freeze.json")["files_sha256"]
    for name in ("fronts.py", "checks.py", "protocol.json"):
        require(digest(SOURCE / name) == pin[name], f"unchanged source implementation {name}")
    prior = load(SOURCE / "protocol.json")
    require(all(prior[k] == plan[k] for k in ("dataset_doi", "transverse_span_mm")), "exact source units and support")
    return prior


def profiles(plan, prior, fronts, audit):
    corpus = fronts.bind(prior)
    order = load(ORDER / "results/study.json")["specimens"]
    source_rows = 0
    data = {}
    span = list(map(Q, plan["transverse_span_mm"]))
    probes = list(map(Q, prior["probe_fractions"]))
    for name, source in sorted(corpus.items()):
        scans = []
        require(sorted(source) == order[name]["cycles"] and Q(order[name]["critical_pair"]["largest_axial_drop_mm"]) < 0,
                "same admitted globally increasing source cycle profiles")
        for cycle, path in sorted(source.items()):
            raw = fronts.read(path, name == "DEM_02")
            require(raw == audit.reread(path, name == "DEM_02"), "independent exact coordinate decode")
            crop = fronts.crop(raw, *span)
            geometry = fronts.geometry(crop, probes)
            audit.check_geometry(raw, crop, probes, geometry)
            scans.append(Profile(cycle, crop, geometry["width_mean_mm"]))
            source_rows += len(raw.positions)
        data[name] = scans
    require(source_rows == prior["expected_source_rows"], "all original published rows reconciled")
    return data, source_rows


def score(plan, models, origin, truth, fronts, audit):
    curves = {row.curve for model in models.values() for row, _ in model.terms}
    curves.add(truth.curve)
    grid = sorted({x for c in curves for x in c.positions})
    values = {c: tuple(c.at(x) for x in grid) for c in curves}
    checked = {c: audit.interpolate(c, grid) for c in curves}
    observed = values[truth.curve]
    observed_reference = checked[truth.curve]
    starting = values[origin.curve]
    peak = max(observed)
    result = {}
    scale = plan["area_ticks_per_square_mm"]
    for name, model in models.items():
        features = [(values[row.curve], checked[row.curve], weight) for row, weight in model.terms]
        pred = []
        ref = []
        for index in range(len(grid)):
            pred.append(model.offset + sum(weight * row[index] for row, _, weight in features))
            ref.append(model.offset + sum(weight * row[index] for _, row, weight in features)
                       - observed_reference[index])
        residual = [x - y for x, y in zip(pred, observed, strict=True)]
        require(residual == ref and all(a >= b for a, b in zip(pred, starting, strict=True)),
                "independently verified affine predictions and nondecreasing front bound")
        record = fronts.errors(grid, residual, scale, fronts.absolute_area)
        audit.check_errors(grid, ref, record, scale)
        result[name] = {**record, "signed_leading_error_mm": max(pred) - peak,
                        "largest_pointwise_underprediction_mm": max(Q(0), -min(ref)),
                        "forecast_mean_advance_mm": model.width_mean() - origin.width_mean}
    return result, len(grid) - 1


def summarize(rows, arms):
    output = {}
    for arm in arms:
        measures = [row["scores"][arm] for row in rows if arm in row["scores"]]
        n = len(measures)
        if n:
            output[arm] = {
                "cases": n,
                "mean_width_MAE_mm": [sum(x["width_MAE_mm"][i] for x in measures) / n for i in range(2)],
                "maximum_error_mm": max(x["maximum_error_mm"] for x in measures),
                "maximum_pointwise_underprediction_mm": max(x["largest_pointwise_underprediction_mm"] for x in measures),
                "mean_absolute_leading_error_mm": sum(abs(x["signed_leading_error_mm"]) for x in measures) / n,
            }
    return output


def contrast(rows, spatial, uniform):
    better = worse = 0
    for row in rows:
        s = row["scores"][spatial]["width_MAE_mm"]
        u = row["scores"][uniform]["width_MAE_mm"]
        better += s[1] < u[0]
        worse += u[1] < s[0]
    return {"spatial_better": better, "uniform_better": worse, "unresolved_or_tied": len(rows) - better - worse}


def calculate(plan, pin):
    prior = inputs(plan)
    sys.path.insert(0, str(SOURCE))
    import fronts
    import checks

    data, row_count = profiles(plan, prior, fronts, checks)
    pair = plan["repeat_pair"]
    views = {}
    counts = {"coordinate_rows": row_count, "cases": 0, "scored_profiles": 0, "verified_error_segments": 0}
    for source, target in (pair, pair[::-1]):
        donor, actual = data[source], data[target]
        require(len(donor) == len(actual) == 8, "two matched eight-checkpoint sequences")
        offsets = [abs(a.cycle - b.cycle) for a, b in zip(donor, actual, strict=True)]
        require(max(offsets) == plan["maximum_checkpoint_cycle_offset"], "registered nominal correspondence")
        rows = []
        for j in range(len(actual) - 1):
            history = actual[:j + 1]
            model, info = predictions(history, actual[j + 1].cycle, donor, plan["lower_load_checkpoints"])
            scores, segments = score(plan, model, history[-1], actual[j + 1], fronts, checks)
            rows.append({**info, "target_issue_cycle": actual[j].cycle, "target_query_cycle": actual[j + 1].cycle,
                         "donor_start_cycle": donor[j].cycle, "donor_end_cycle": donor[j + 1].cycle,
                         "target_feature_cycles": [r.cycle for r in history], "scores": scores})
            counts["cases"] += 1
            counts["scored_profiles"] += len(scores)
            counts["verified_error_segments"] += segments * len(scores)
        arms = list(rows[-1]["scores"])
        pooled = summarize(rows, arms)
        uniform = pooled["donor_uniform"]["mean_width_MAE_mm"]
        local = pooled["donor_spatial"]["mean_width_MAE_mm"]
        views[f"{source}_to_{target}"] = {
            "pooled": pooled, "raw_spatial_contrast": contrast(rows, "donor_spatial", "donor_uniform"),
            "phase_spatial_contrast": contrast(rows, "phase_spatial", "phase_uniform"),
            "raw_spatial_lower_pooled_error_certified": local[1] < uniform[0],
            "by_load": {phase: summarize([r for r in rows if r["phase"] == phase], arms)
                        for phase in ("lower_load", "transition", "higher_load")},
            "secant_common_cases": summarize([r for r in rows if "target_secant" in r["scores"]], arms),
            "cases": rows,
        }
    return {"status": "PASS", "version": plan["version"], "dataset_doi": plan["dataset_doi"], "freeze_sha256": pin,
            "counts": counts, "directions": views}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    manifest = {"version": plan["version"], "before_first_forecast_comparison": True,
                "files_sha256": {name: digest(HERE/name) for name in FROZEN}}
    if args.action == "freeze":
        inputs(plan)
        with freeze.open("xb") as stream:
            stream.write(encoded(manifest))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == manifest, "external pin and frozen forecast")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out/"first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    body = encoded(calculate(plan, pin))
    path = out / "study.json"
    if args.action == "capture":
        with path.open("xb") as stream:
            stream.write(body)
    else:
        require(path.read_bytes() == body, "exact forecast replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(path)}))


if __name__ == "__main__":
    main()
