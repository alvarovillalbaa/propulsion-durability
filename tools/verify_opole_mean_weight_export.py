"""Verify the mean-weight study in an isolated Gitless export."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/opole-mean-weight-transfer-v1.0.1"
PARENT = OWNER / "docs/results/2026/12-02/opole-censored-program-transfer-verification.json"


def manifest(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned mean-weight method")
    method = read(freeze)
    pin = method["parent_receipt_sha256"]
    require(digest(PARENT) == pin, "pinned prior programme-transfer receipt")
    files = {OWNER / path: value for path, value in read(PARENT)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    checker = Path(__file__).resolve()
    files.update({PARENT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin,
                  first: digest(first), checker: digest(checker)})
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    files.update({OWNER / n: h for n, h in method["preserved_first_capture_sha256"].items()})
    for path, expected in files.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
                and digest(path) == expected, "confined pinned source")
    return files


def check(stage, action, runtime, freeze_pin, study_pin):
    entry = (STUDY / "recapture.py").relative_to(OWNER)
    cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), str(entry), action,
           "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
    output = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
    require(output.returncode == 0, output.stderr)
    if action == "audit":
        proof = json.loads(output.stdout)
        require(proof["status"] == "PASS" and proof["study_sha256"] == study_pin, "independent audit of the pinned result")
        cmd[-1] = "0" * 64
        control = "wrong study pin rejected"
    else:
        require(output.stdout.strip() == study_pin, "byte-identical outcome")
        proof = None
        cmd[-3] = "0" * 64
        control = "wrong freeze pin rejected"
    bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
    require(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect pin refused")
    print(f"Gitless Opole mean-weight {action} passed", file=sys.stderr, flush=True)
    return proof, control


def verify(freeze_pin, study_pin, runtimes):
    files = manifest(freeze_pin, study_pin)
    size = sum(path.stat().st_size for path in files)
    require(size <= 4*1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="ae05-mean-weight-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            dst = stage / src.relative_to(OWNER)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == expected, "identical staged source bytes")
        require(not any(stage.rglob(".git")), "Gitless stage")
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = {action: pool.submit(check, stage, action, runtime, freeze_pin, study_pin)
                     for action, runtime in runtimes.items()}
            outcomes = {action: task.result() for action, task in tasks.items()}
    require(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": outcomes["audit"][0], "wrong_pin_controls": {action: v[1] for action, v in outcomes.items()},
            "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
            "temporary_export_removed": True, "denial_probes_per_process": 6,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()},
            "runtimes": {action: subprocess.check_output([p, "--version"], text=True).strip()
                         for action, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
