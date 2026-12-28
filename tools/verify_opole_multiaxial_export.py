"""Replay the source-bound fatigue order and verify each exact certificate."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/opole-multiaxial-order-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned multiaxial method")
    files = {STUDY / n: h for n, h in read(freeze)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    files.update({freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    size = sum(path.stat().st_size for path in files)
    require(size <= 1024**2, "one bounded workbook and certificates")
    with TemporaryDirectory(prefix="ae05-opole-multiaxial-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, pin in files.items():
            require(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
                    and digest(path) == pin, "confined verified payload")
            target = stage / path.relative_to(OWNER)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, target)
            require(digest(target) == pin, "same staged input")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY / "run.py").relative_to(OWNER))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=60)
            require(got.returncode == 0, got.stderr)
            report = None
            if action == "audit":
                report = json.loads(got.stdout)
                require(report["status"] == "PASS" and report["study_sha256"] == study_pin, "same independent audit")
                index = -1
            else:
                require(got.stdout.strip() == study_pin, "byte-identical fatigue order")
                index = -3
            cmd[index] = "0" * 64
            wrong = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            require(wrong.returncode != 0 and "pinned" in wrong.stderr, "incorrect freeze or outcome pin rejected")
            return report

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, audit = pool.map(verify_action, ("replay", "audit"))
    require(replay is None and audit is not None and not stage.exists()
            and all(digest(path) == pin for path, pin in files.items()), "stage removed and inputs retained")
    return {
        "status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
        "independent_audit": audit, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
        "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
        "temporary_export_removed": True, "denial_probes_per_process": 6,
        "files_sha256": {str(p.relative_to(OWNER)): h for p, h in files.items()},
        "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
