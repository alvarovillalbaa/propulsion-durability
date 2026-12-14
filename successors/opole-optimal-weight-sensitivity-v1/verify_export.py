"""Verify the frozen weight sensitivity in a read-only Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from run_optimal_sensitivity import FREEZE, HERE, OUT, OWNER, RECEIPT, bind, digest, need, read

sys.path.insert(0, str(OWNER / "tools"))
from verify_common_scale_export import WRAPPER


def verify(freeze_pin, study_pin, runtimes):
    *_, method = bind()
    need(digest(FREEZE) == freeze_pin and read(FREEZE) == method, "pinned optimal-weight method")
    files = read(RECEIPT)["files_sha256"] | {str((HERE/n).relative_to(OWNER)): h for n, h in method["files_sha256"].items()}
    first = OUT / "first-attempt.json"
    files.update({str(p.relative_to(OWNER)): h for p, h in (
        (RECEIPT, method["separate_weight_receipt_sha256"]), (FREEZE, freeze_pin), (OUT / "study.json", study_pin),
        (first, digest(first)))})
    for name, expected in files.items():
        src = OWNER / name
        need(src.is_relative_to(OWNER) and src.resolve() == src and ".git" not in src.relative_to(OWNER).parts
             and digest(src) == expected, "confined pinned source")
    size = sum((OWNER / p).stat().st_size for p in files)
    need(size < 4 * 1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="ae05-optimal-weights-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, expected in files.items():
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(OWNER / path, dst)
            need(digest(dst) == expected, "identical staged sources")
        need(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((HERE / "run_optimal_sensitivity.py").relative_to(OWNER))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            need(got.returncode == 0, got.stderr)
            cmd[-1] = "0" * 64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned optimal-weight result" in bad.stderr, "incorrect study hash refused")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, report = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(report)
    need(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "exact replay and independent audit")
    need(not stage.exists() and all(digest(OWNER / p) == h for p, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "gitless": True, "denial_probes_per_process": 6,
            "wrong_study_hash_rejected_by": list(runtimes), "source_files": len(files), "logical_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True, "files_sha256": files,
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
