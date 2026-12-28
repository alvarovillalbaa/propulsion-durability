"""Capture and replay the two-image registration study."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path

from registration import Layout, compare


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-directional-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/crack-front-directional-verification.json"
FILES = ("README.md", "protocol.json", "registration.py", "run.py", "audit.py", "tests/test_registration.py")
ARMS = ("independent_probes", "affine_free", "shared_offset", "shared_offset_and_tilt")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def input_folds(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "exact parent receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["source"]["doi"] == plan["dataset_doi"], "same admitted source")
    for file, pin in receipt["artifacts_sha256"].items():
        require(digest(OWNER / file) == pin, f"unchanged parent {file}")
    parent = load(PARENT / "results/study.json")
    require(parent["status"] == "PASS" and parent["counts"]["source_bodies"] == 24, "parent capture complete")
    require(digest(PARENT / "freeze.json") == parent["freeze_sha256"], "same fitted parameters")
    return parent["folds"]


def subtract(before, after):
    if before["status"] == "contradictory" or after["status"] == "contradictory":
        return None
    return Q(after["lower_mm"]) - Q(before["upper_mm"]), Q(after["upper_mm"]) - Q(before["lower_mm"])


def arm_summary(rows, arm):
    bounds = [(r["difference_mm"][arm], r["archived_change_mm"]) for r in rows if r["difference_mm"][arm] is not None]
    misses = [max(Q(0), lo - truth, truth - hi) for (lo, hi), truth in bounds]
    return {"bounded": len(bounds), "contradictory": len(rows) - len(bounds), "included": misses.count(Q(0)),
            "positive_lower": sum(lo > 0 for (lo, _), _ in bounds),
            "mean_width_mm": sum(hi - lo for (lo, hi), _ in bounds) / len(bounds) if bounds else None,
            "maximum_miss_mm": max(misses, default=None)}


def calculate(plan, folds, pin):
    width, offset, tilt, local, error = [Q(plan[key]) for key in (
        "transverse_span_mm", "offset_mm", "edge_to_edge_tilt_mm", "local_error_mm", "absolute_probe_error_mm")]
    require(offset + tilt / 2 + local == error, "affine marginal does not exceed inherited error")
    outcome = {}
    for key, fold in folds.items():
        sites = tuple(map(Q, fold["sites_mm"]))
        require(len(sites) == 3 and 0 < sites[0] < sites[1] < sites[2] < width, "pinned ordered interior probes")
        layout = Layout(sites, width, *(Q(fold[key]) for key in (
            "rise_mm_per_mm", "fall_mm_per_mm", "tube_diameter_mm")))
        frames = fold["by_axial_error"][str(error)]["cases"]
        require([row["target"] for row in frames] == fold["target_profiles"], "unchanged reserved identities")
        rows = []
        for before, after in pairwise(frames):
            require(before["target"][0] == after["target"][0] and before["target"][1] < after["target"][1],
                    "ordered adjacent checkpoints in one specimen")
            readings = [list(map(Q, r["readings_mm"])) for r in (before, after)]
            record = compare(layout, *readings, offset, tilt, local)
            both_member = before["whole_front_compatible"] and after["whole_front_compatible"]
            truth = Q(after["peak_mm"]) - Q(before["peak_mm"])
            all_bands = {"independent_probes": subtract(before, after), **{a: record[a] for a in ARMS[1:]}}
            if both_member:
                require(all(b is not None and b[0] <= truth <= b[1] for b in all_bands.values()),
                        "admitted fronts remain compatible")
            rows.append({"earlier": before["target"], "later": after["target"], "both_fronts_compatible": both_member,
                         "archived_change_mm": truth, "difference_mm": all_bands,
                         "tilt_domains_mm": {k: v for k, v in record.items() if k.endswith("_tilt_mm")}})
        outcome[key] = {"rows": rows, "by_arm": {arm: arm_summary(rows, arm) for arm in ARMS}}
    require(sorted(len(f["rows"]) for f in outcome.values()) == [3, 3, 7], "all paired archive roles")
    high = outcome["40_to_50_Nm"]
    shared, free = "shared_offset_and_tilt", "affine_free"
    primary = high["by_arm"][shared]["included"] == 7 and all(
        (bounds := row["difference_mm"])[shared][1] - bounds[shared][0] < bounds[free][1] - bounds[free][0]
        for row in high["rows"])
    return {"version": plan["version"], "status": "PASS", "freeze_sha256": pin, "folds": outcome,
            "archive_peak_pairs": 13, "primary_criterion_met": primary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    inherited = input_folds(plan)
    freeze = HERE / "freeze.json"
    baseline = {"version": plan["version"], "before_first_registration_score": True,
                "files_sha256": {p: digest(HERE / p) for p in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as writer:
            writer.write(encode(baseline))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == baseline, "external freeze pin and unchanged study sources")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def keep(file, data):
        path = out / file
        if args.action == "capture":
            with path.open("xb") as writer:
                writer.write(encode(data))
        else:
            require(path.read_bytes() == encode(data), f"byte-identical {file}")

    keep("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = calculate(plan, inherited, pin)
    keep("study.json", result)
    print(json.dumps({"status": "PASS", "criterion_met": result["primary_criterion_met"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
