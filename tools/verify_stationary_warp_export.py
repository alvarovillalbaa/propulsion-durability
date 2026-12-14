"""Verify stationary spline certificates in a bounded Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/gfrp-stationary-warp-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-shared-optics-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned stationary warp method")
    method = read(freeze)
    pin = method["optics_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned shared-optics receipt")
    prior = read(RECEIPT)
    span = prior["post_capture_necessary_shift_span"]
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    files = {**{OWNER / name: h for name, h in prior["files_sha256"].items()},
             **{STUDY / name: h for name, h in method["files_sha256"].items()},
             OWNER / span["script"]: span["script_sha256"], RECEIPT: pin,
             freeze: freeze_pin, first: digest(first), STUDY / "results/study.json": study_pin, tool: digest(tool)}
    size = sum(path.stat().st_size for path in files)
    require(size <= 16*1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae05-stationary-warp-", dir="/private/tmp") as tmp:
        stage = Path(tmp) / OWNER.name
        for src, h in files.items():
            require(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == h, "confined verified input")
            dst = stage / src.relative_to(OWNER)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == h, "pinned staged bytes")
        require(not list(stage.rglob(".git")), "Gitless staged tree")
        entry = str((STUDY / "run_stationary_warp.py").relative_to(OWNER))

        def verify_action(action, runtime):
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            require(got.returncode == 0, got.stderr)
            audit = None
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0"*64
                label = "wrong study pin rejected"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical stationary warp replay")
                cmd[-3] = "0"*64
                label = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "wrong hash rejected")
            return action, audit, label

        audit, controls = None, {}
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(verify_action, action, runtime) for action, runtime in runtimes.items()]
            for task in as_completed(tasks):
                action, independently, label = task.result()
                if independently is not None:
                    audit = independently
                controls[action] = label
                print(f"Gitless stationary warp {action} passed", file=sys.stderr, flush=True)
    require(audit is not None and not Path(tmp).exists() and all(digest(src) == h for src, h in files.items()),
            "stage cleared and inputs retained")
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
