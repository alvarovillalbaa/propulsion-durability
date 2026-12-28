"""Replay and audit lower endpoint calibration in a small Gitless stage."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/opole-censored-lower-calibration-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned censoring method")
    method = read(freeze)
    paths = {OWNER / p: h for p, h in method["source_sha256"].items()}
    paths.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    paths.update({freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    for path in (Path(__file__).resolve(), Path(__file__).with_name("verify_common_scale_export.py").resolve()):
        paths[path] = digest(path)
    size = sum(path.stat().st_size for path in paths)
    require(size < 2 * 1024**2, "bounded hardlink stage")
    verified = {}
    with TemporaryDirectory(prefix="ae05-opole-censored-lower-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, expected in paths.items():
            relative = path.relative_to(OWNER)
            require(path.resolve() == path and ".git" not in relative.parts and digest(path) == expected,
                    "confined verified source")
            dst = stage / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, dst)
            require(digest(dst) == expected, "identical staged input")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY / "run_censored_lower.py").relative_to(OWNER))
        for action, index in (("replay", -3), ("audit", -1)):
            command = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                       "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=60)
            require(got.returncode == 0, got.stderr)
            verified[action] = got.stdout.strip()
            command[index] = "0" * 64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned censoring" in bad.stderr, "incorrect pin rejected")
    audit = json.loads(verified["audit"])
    require(verified["replay"] == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
            "byte-identical replay and independent exact audit")
    require(not stage.exists() and all(digest(src) == h for src, h in paths.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "gitless": True, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "denial_probes_per_process": 6, "source_files": len(paths), "logical_source_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in paths.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    report = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(report, sort_keys=True, indent=2))
