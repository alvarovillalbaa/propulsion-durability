"""Freeze, capture and replay GFRP band contrast measurements."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from bands import project, bounds


HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("benchmark-crack-front-v1")
METHOD = ("README.md", "protocol.json", "bands.py", "run.py", "audit.py", "tests/test_bands.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def admit(plan):
    manifest = PARENT / "freeze.json"
    require(digest(manifest) == plan["source_freeze_sha256"], "pinned benchmark freeze")
    for name, pin in read(manifest)["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged benchmark method {name}")
    sys.path.insert(0, str(PARENT))
    import fronts
    sys.path.pop(0)
    protocol = read(PARENT / "protocol.json")
    return fronts, protocol, fronts.bind(protocol)


def study(plan, pin, fronts, source, roster):
    edges = tuple(map(Q, plan["band_edges_mm"]))
    widths = (edges[1] - edges[0], edges[2] - edges[1], edges[3] - edges[2])
    require(widths[0] == widths[2] and widths[1] == 2 * widths[0], "balanced spatial contrast")
    arms = {tag: (Q(arm["radius_mm"]), Q(arm["drift_mm"])) for tag, arm in plan["shift_arms"].items()}
    require(all(0 <= drift <= 2 * radius for radius, drift in arms.values()), "registered shift domain")
    max_radius = max(radius for radius, _ in arms.values())
    result = {}
    sample_count = 0
    for name, checkpoints in sorted(roster.items()):
        projections, total = {}, {}
        cycles = sorted(checkpoints)
        for cycle in cycles:
            curve = fronts.read(checkpoints[cycle], name == "DEM_02")
            sample_count += len(curve.positions)
            projections[cycle], total[cycle] = project(curve, edges, max_radius)
        rows = []
        for earlier, later in [*zip(cycles, cycles[1:]), (cycles[0], cycles[-1])]:
            intervals = {}
            for arm, (radius, drift) in arms.items():
                low, high = bounds(projections[earlier], projections[later], radius, drift)
                sign = "outer" if low[0] > 0 else "center" if high[0] < 0 else "unresolved"
                intervals[arm] = {"lower": low, "upper": high, "sign": sign}
            rows.append({"cycles": [earlier, later], "nominal_total_growth_mm2": total[later] - total[earlier],
                         "shift_arms": intervals})
        counts = {arm: Counter(row["shift_arms"][arm]["sign"] for row in rows[:-1]) for arm in arms}
        result[name] = {"pairs": rows, "adjacent_sign_counts": counts}
    require(sample_count == source["expected_source_rows"], "frozen source row count")
    return {"study": plan["study"], "freeze_sha256": pin, "source_samples": sample_count,
            "endpoint_fields": ["contrast_mm2", "earlier_shift_mm", "later_shift_mm"], "specimens": result}


def manifest(plan):
    return {"study": plan["study"], "before_first_band_comparison": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD}}


def verify(plan, pin):
    freeze = HERE / "freeze.json"
    require(digest(freeze) == pin and read(freeze) == manifest(plan), "external pin and frozen band method")


def marker(plan, pin):
    return encode({"exclusive": True, "study": plan["study"], "freeze_sha256": pin})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = admit(plan)
    if args.action == "freeze":
        with (HERE / "freeze.json").open("xb") as stream:
            stream.write(encode(manifest(plan)))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    verify(plan, pin)
    root = HERE / "results"
    attempt = root / "first-attempt.json"
    result = root / "study.json"
    if args.action == "capture":
        root.mkdir()
        with attempt.open("xb") as stream:
            stream.write(marker(plan, pin))
        record = encode(study(plan, pin, *source))
        with result.open("xb") as stream:
            stream.write(record)
    else:
        require(attempt.read_bytes() == marker(plan, pin), "unchanged exclusive first attempt marker")
        require(result.read_bytes() == encode(study(plan, pin, *source)), "byte-identical band growth replay")
    print(json.dumps({"status": "PASS", "study_sha256": digest(result)}))


if __name__ == "__main__":
    main()
