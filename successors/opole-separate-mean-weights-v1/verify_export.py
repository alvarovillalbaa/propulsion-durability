"""Replay separate weights and audit their square from pinned Gitless files."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from run_separate_weights import FREEZE, HERE, OUT, OWNER, RECEIPT, bind, digest, need, read

sys.path.insert(0, str(OWNER / "tools"))
from verify_common_scale_export import WRAPPER


def verify(freeze_pin, study_pin, runtimes):
    _, method = bind()
    need(digest(FREEZE) == freeze_pin and read(FREEZE) == method, "pinned separate-weight method")
    files = read(RECEIPT)["files_sha256"] | {str((HERE/n).relative_to(OWNER)): h for n, h in method["files_sha256"].items()}
    first = OUT / "first-attempt.json"
    files.update({str(p.relative_to(OWNER)): h for p, h in (
        (RECEIPT, method["cross_material_receipt_sha256"]), (FREEZE, freeze_pin),
        (OUT / "study.json", study_pin), (first, digest(first)))})
    size = 0
    for path, expected in files.items():
        src = OWNER / path
        need(src.is_relative_to(OWNER) and src.resolve() == src and ".git" not in src.relative_to(OWNER).parts
             and digest(src) == expected, "confined pinned input")
        size += src.stat().st_size
    need(size < 4*1024**2, "bounded input stage")
    results = {}
    with TemporaryDirectory(prefix="ae05-separate-weights-", dir="/private/tmp") as name:
        stage = Path(name)
        for path, expected in files.items():
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(OWNER / path, dst)
            need(digest(dst) == expected, "identical staged sources")
        need(not any(stage.rglob(".git")), "Gitless stage")
        entry = str((HERE / "run_separate_weights.py").relative_to(OWNER))
        for action, python in runtimes.items():
            cmd = [python, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            need(got.returncode == 0, got.stderr)
            results[action] = got.stdout.strip()
            cmd[-1] = "0" * 64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned separate-weight result" in bad.stderr, "incorrect study hash refused")
    audit = json.loads(results["audit"])
    need(results["replay"] == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "byte-identical replay and independent exact audit")
    need(not stage.exists() and all(digest(OWNER / p) == h for p, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "gitless": True,
            "wrong_study_hash_rejected_by": list(runtimes), "denial_probes_per_process": 6,
            "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0,
            "temporary_export_removed": True, "files_sha256": files,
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
