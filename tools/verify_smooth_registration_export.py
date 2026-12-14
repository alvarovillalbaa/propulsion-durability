"""Verify smooth axial registration in an isolated Gitless tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/gfrp-smooth-registration-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-quadratic-registration-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned smooth registration method")
    method = read(freeze)
    pin = method["quadratic_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned quadratic receipt")
    prior = read(RECEIPT)["files_sha256"]
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    files = {**{OWNER / name: h for name, h in prior.items()},
             **{STUDY / name: h for name, h in method["files_sha256"].items()},
             RECEIPT: pin, freeze: freeze_pin, first: digest(first),
             STUDY / "results/study.json": study_pin, tool: digest(tool)}
    size = sum(path.stat().st_size for path in files)
    require(size <= 16*1024**2, "bounded hardlinked input stage")
    controls = {}
    with TemporaryDirectory(prefix="ae05-smooth-registration-", dir="/private/tmp") as tmp:
        stage = Path(tmp) / OWNER.name
        for src, h in files.items():
            require(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == h, "confined verified input")
            dst = stage / src.relative_to(OWNER)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == h, "pinned staged bytes")
        require(not list(stage.rglob(".git")), "Gitless staged tree")
        entry = str((STUDY / "run_smooth.py").relative_to(OWNER))
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0"*64
                controls[action] = "wrong study pin rejected"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical smooth-registration replay")
                cmd[-3] = "0"*64
                controls[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "wrong hash rejected")
            print(f"Gitless smooth registration {action} passed", file=sys.stderr, flush=True)
    require(not Path(tmp).exists() and all(digest(src) == h for src, h in files.items()), "stage cleared and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "wrong_pin_controls": controls, "source_files": len(files), "logical_source_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True, "gitless": True, "denial_probes_per_process": 6,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
