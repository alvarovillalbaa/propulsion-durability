"""Replay and independently audit quadratic registration in isolation."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/gfrp-quadratic-registration-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-relative-strip-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned quadratic freeze")
    method = read(freeze)
    require(digest(RECEIPT) == method["previous_receipt_sha256"], "pinned relative-strip receipt")
    paths = {OWNER / path: pin for path, pin in read(RECEIPT)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    paths.update({RECEIPT: method["previous_receipt_sha256"], freeze: freeze_pin,
                  STUDY / "results/study.json": study_pin, first: digest(first), tool: digest(tool)})
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    for src, pin in paths.items():
        require(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == pin, "confined verified source")
    size = sum(p.stat().st_size for p in paths)
    require(size <= 16 * 1024**2, "bounded hardlinked input stage")

    with TemporaryDirectory(prefix="ae05-quadratic-registration-", dir="/private/tmp") as tmp:
        stage = Path(tmp) / OWNER.name
        for src, pin in paths.items():
            dst = stage / src.relative_to(OWNER)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "same staged source bytes")
        require(not (stage / ".git").exists(), "Gitless staged files")
        audit, negatives = None, {}
        entry = str((STUDY / "run_bow.py").relative_to(OWNER))
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0"*64
                negatives[action] = "wrong study pin rejected"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical quadratic replay")
                cmd[-3] = "0"*64
                negatives[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "wrong study or freeze hash unexpectedly admitted")
            print(f"Gitless quadratic registration {action} passed", file=sys.stderr, flush=True)
    require(not Path(tmp).exists() and all(digest(src) == pin for src, pin in paths.items()),
            "temporary stage removed with retained source")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "wrong_pin_controls": negatives,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in paths.items()},
            "source_files": len(paths), "logical_source_bytes": size, "payload_bytes_copied": 0,
            "gitless": True, "temporary_export_removed": True, "denial_probes_per_process": 6,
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
