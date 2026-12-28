"""Verify the assignment census in a read-only Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/opole-calibration-assignment-v1.0.1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned calibration-assignment method")
    method = read(freeze)
    files = {OWNER / p: h for p, h in method["source_sha256"].items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    files.update({freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    here = Path(__file__).resolve()
    for path in (here, here.with_name("verify_common_scale_export.py")):
        files[path] = digest(path)
    size = sum(path.stat().st_size for path in files)
    require(size < 8 * 1024**2, "bounded hardlinked verification stage")
    with TemporaryDirectory(prefix="ae05-opole-assignment-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, expected in files.items():
            relative = path.relative_to(OWNER)
            require(path.resolve() == path and ".git" not in relative.parts and digest(path) == expected, "confined verified input")
            dst = stage / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, dst)
            require(digest(dst) == expected, "identical staged input")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY / "run_assignment.py").relative_to(OWNER))

        def verify_action(action):
            command = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                       "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=600)
            require(got.returncode == 0, got.stderr)
            command[-3 if action == "replay" else -1] = "0"*64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned calibration-assignment" in bad.stderr, "incorrect pin rejected")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(independent)
    require(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
            "byte-identical replay and independent exact audit")
    require(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "gitless": True, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "denial_probes_per_process": 6, "source_files": len(files), "logical_source_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()},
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
