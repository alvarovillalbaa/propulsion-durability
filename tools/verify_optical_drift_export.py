"""Verify the frozen DEM_02 optical-drift study in an isolated source stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER/"successors/gfrp-optical-drift-v1"
RECEIPT = OWNER/"docs/results/2026/12-02/gfrp-optical-shift-kernel-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY/"freeze.json"
    require(digest(freeze) == freeze_pin, "pinned optical drift method")
    method = read(freeze)
    pin = method["kernel_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned translated-kernel receipt")
    files = {OWNER/p: h for p, h in read(RECEIPT)["files_sha256"].items()}
    first, tool = STUDY/"results/first-attempt.json", Path(__file__).resolve()
    files.update({RECEIPT: pin, freeze: freeze_pin, STUDY/"results/study.json": study_pin,
                  first: digest(first), tool: digest(tool)})
    files.update({STUDY/p: h for p, h in method["files_sha256"].items()})
    for path, h in files.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
                and digest(path) == h, "confined verified input")
    size = sum(path.stat().st_size for path in files)
    require(size <= 20*1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae05-optical-drift-", dir="/private/tmp") as tmp:
        stage = Path(tmp)/OWNER.name
        for src, h in files.items():
            path = stage/src.relative_to(OWNER)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            require(digest(path) == h, "pinned staged payload")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY/"run_drift.py").relative_to(OWNER))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=900)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                result = json.loads(got.stdout)
                require(result["status"] == "PASS" and result["study_sha256"] == study_pin, "independent drift proof")
                index = -1
            else:
                require(got.stdout.strip() == study_pin, "byte-identical drift replay")
                result = None
                index = -3
            cmd[index] = "0"*64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect input pin refused")
            return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, audit = pool.map(verify_action, ("replay", "audit"))
    require(replay is None and audit is not None and not stage.exists()
            and all(digest(path) == h for path, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "source_files": len(files), "logical_source_bytes": size, "payload_bytes_copied": 0, "gitless": True,
            "temporary_export_removed": True, "denial_probes_per_process": 6,
            "files_sha256": {str(p.relative_to(OWNER)): h for p, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
