"""Replay the frozen design with profile lookup outside the knot loop."""

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("crack-front-moment-clock-v1")
FROZEN = ("README.md", "deviation.json", "run.py", "tests/test_combination.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def faster_combine(terms, points, values):
    weighted_arrays = [(values[profile.curve], weight) for profile, weight in terms]
    return [sum(weight * array[index] for array, weight in weighted_arrays)
            for index in range(len(points))]


def original():
    spec = importlib.util.spec_from_file_location("frozen_moment_clock", PARENT / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def binding(deviation):
    freeze, attempt = PARENT / "freeze.json", PARENT / "results/first-attempt.json"
    require(digest(freeze) == deviation["parent_freeze_sha256"]
            and digest(attempt) == deviation["parent_first_attempt_sha256"],
            "preserved original freeze and first attempt")
    for name, expected in load(freeze)["files_sha256"].items():
        require(digest(PARENT / name) == expected, f"frozen original {name}")
    require(not (PARENT / "results/study.json").exists(), "recorded termination before a scientific output")
    return original()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    deviation = load(HERE / "deviation.json")
    module = binding(deviation)
    plan = load(PARENT / "protocol.json")
    sparse, design = module.bind(plan)
    version = deviation["version"]
    freeze = HERE / "freeze.json"
    payload = {"version": version, "before_first_corrected_scoring": True,
               "files_sha256": {name: digest(HERE / name) for name in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as out:
            out.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external pin and frozen performance correction")
    directory = HERE / "results"
    capture = args.action == "capture"
    if capture:
        directory.mkdir()

    def retain(name, value):
        path, body = directory / name, encoded(value)
        if capture:
            with path.open("xb") as out:
                out.write(body)
        else:
            require(path.read_bytes() == body, f"exact corrected replay {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    # The imported private module keeps the original code; this successor substitutes one kernel.
    module.combine = faster_combine
    result = module.study(plan | {"version": version}, sparse, design, pin)
    retain("study.json", result)
    print(json.dumps({"status": "PASS", "counts": result["counts"],
                      "study_sha256": digest(directory / "study.json")}))


if __name__ == "__main__":
    main()
