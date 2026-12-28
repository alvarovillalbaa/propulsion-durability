"""Verify exact directional life calibration in a bounded Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/opole-directional-calibration-v1.0.1"
PARENT = OWNER / "successors/opole-programme-calibration-v1"
RECEIPT = OWNER / "docs/results/2026/12-03/opole-programme-calibration-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned directional decoding method")
    method = read(freeze)
    pin = method["symmetric_receipt_sha256"]
    require(digest(RECEIPT) == pin, "verified symmetric calibration archive")
    parent = read(RECEIPT)
    files = {OWNER / p: h for p, h in method["predecessor_files_sha256"].items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    files.update({PARENT / "freeze.json": parent["freeze_sha256"], PARENT / "results/study.json": parent["study_sha256"],
                  RECEIPT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    for path in (Path(__file__).resolve(), Path(__file__).with_name("verify_common_scale_export.py").resolve()):
        files[path] = digest(path)
    for path, h in files.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
                and digest(path) == h, "confined verified inputs")
    size = sum(path.stat().st_size for path in files)
    require(size < 2*1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae05-opole-directional-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src.relative_to(OWNER)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            require(digest(path) == expected, "identical source bytes")
        require(not any(stage.rglob(".git")), "Gitless artifact stage")

        def verify_action(action):
            entry = str((STUDY / "run_normalized.py").relative_to(OWNER))
            command = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                       "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=60)
            require(got.returncode == 0, got.stderr)
            command[-3 if action == "replay" else -1] = "0"*64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned directional decoding" in bad.stderr, "incorrect pin rejected")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(independent)
    require(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
            "byte-identical replay and independent exact audit")
    require(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "gitless": True,
            "wrong_pin_controls": {"replay": "freeze", "audit": "study"}, "denial_probes_per_process": 6,
            "source_files": len(files), "logical_source_bytes": size, "payload_bytes_copied": 0,
            "temporary_export_removed": True, "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()},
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
