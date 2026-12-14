"""Exclusive frozen descriptive-coordinate capture and exact-byte replay."""

import argparse
import hashlib
import json
from pathlib import Path
import re

import reported_fatigue as model


HERE = Path(__file__).resolve().parent
IMPORTED_MODEL_SHA256 = hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest()
STUDY_ID = "AE05-reported-coupon-fatigue-v1"
MANDATORY = {"reported_fatigue.py", "study.py", "tests/test_reported_fatigue.py", "README.md",
             "protocol.json", "data.json", "source-audit.md", "independent_check.py"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        model.require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read(path):
    def invalid(value):
        raise ValueError("nonfinite JSON token: " + value)
    return json.loads(path.read_bytes(), object_pairs_hook=no_duplicates, parse_constant=invalid)


def validate_freeze(expected_sha256):
    model.require(isinstance(expected_sha256, str) and re.fullmatch(r"[a-f0-9]{64}", expected_sha256),
                  "explicit root freeze SHA256 required")
    model.require(sha(HERE / "freeze.json") == expected_sha256, "root freeze raw hash differs")
    freeze = read(HERE / "freeze.json")
    files = freeze.get("files")
    model.require(isinstance(files, dict) and MANDATORY <= files.keys(), "freeze lacks mandatory scientific inputs")
    for name, expected in files.items():
        model.require(isinstance(name, str) and not Path(name).is_absolute() and
                      ".." not in Path(name).parts and isinstance(expected, str), "invalid frozen source locator")
        path = HERE / name
        model.require(path.resolve().is_relative_to(HERE.resolve()), "frozen source escapes stage")
        model.require(sha(path) == expected, "frozen file changed: " + name)
    model.require(IMPORTED_MODEL_SHA256 == files["reported_fatigue.py"], "imported model source differs from freeze")
    return files


def generate(expected_freeze_sha256):
    files = validate_freeze(expected_freeze_sha256)
    result = {"schema_version": "reported-coupon-fatigue-study/1.0.0", "study_id": STUDY_ID,
              "freeze_sha256": expected_freeze_sha256, "source_sha256": files,
              "data_file_sha256": sha(HERE / "data.json"), "protocol_file_sha256": sha(HERE / "protocol.json"),
              "evidence_class": "descriptive_published_coordinates", "new_measurements": 0,
              "physical_validation": False}
    try:
        protocol, data = read(HERE / "protocol.json"), read(HERE / "data.json")
        model.require(protocol.get("study_id") == STUDY_ID and protocol.get("numeric_precision") == 60 and
                      protocol.get("numeric_absolute_tolerance") == "1e-45" and
                      protocol.get("source_data") == "data.json", "registered protocol differs")
        model.require(data.get("study_id") == STUDY_ID and data.get("listed_count") == 20 and
                      data.get("reported_count") == 18 and data.get("unknown_unreported_count") == 2,
                      "registered study denominator differs")
        model.require(isinstance(data.get("source"), dict) and data["source"], "source provenance required")
        analysis = model.analyze(data)
        model.require(analysis["orientation_counts"] == {"axial": 10, "circumferential": 8},
                      "registered orientation denominator differs")
        result.update(status="complete" if analysis["numeric_checks_passed"] else "numeric_check_failed", analysis=analysis)
    except Exception as exc:
        result.update(status="analysis_error", error_type=type(exc).__name__, reason=str(exc))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--capture", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args(argv)
    destination = HERE / "results" / "study.json"
    result = generate(args.freeze_sha256)
    if args.capture:
        destination.parent.mkdir(exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(encoded(result))
    else:
        model.require(destination.read_bytes() == encoded(result), "frozen result exact-byte replay differs")
    print(json.dumps({"status": result["status"], "action": "capture" if args.capture else "check",
                      "result_file_sha256": sha(destination)}, sort_keys=True, allow_nan=False))
    return 0 if result["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
