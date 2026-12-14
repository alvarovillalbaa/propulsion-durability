"""Verify the censored programme transfer from a bounded Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/opole-censored-program-transfer-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/opole-multiaxial-order-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned programme transfer method")
    method = read(freeze)
    pin = method["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned Opole load order receipt")
    files = {OWNER / p: h for p, h in read(RECEIPT)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    files.update({RECEIPT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    for path in (Path(__file__).resolve(), Path(__file__).resolve().with_name("verify_common_scale_export.py")):
        files[path] = digest(path)
    for src, expected in files.items():
        require(src.resolve() == src and src.is_relative_to(OWNER) and ".git" not in src.relative_to(OWNER).parts
                and digest(src) == expected, "confined verified workbook inputs")
    size = sum(path.stat().st_size for path in files)
    require(size <= 4*1024**2, "bounded hardlinked input stage")

    with TemporaryDirectory(prefix="ae05-opole-program-transfer-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src.relative_to(OWNER)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            require(digest(path) == expected, "identical source bytes")
        require(not any(stage.rglob(".git")), "Gitless source stage")

        def verify_action(action, runtime):
            entry = str((STUDY / "run_program_transfer.py").relative_to(OWNER))
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                proof = json.loads(got.stdout)
                require(proof["status"] == "PASS" and proof["study_sha256"] == study_pin, "pinned independent programme audit")
                cmd[-1] = "0"*64
                refusal = "wrong study pin rejected"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical exact programme replay")
                proof = None
                cmd[-3] = "0"*64
                refusal = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect freeze or outcome pin unexpectedly admitted")
            return action, refusal, proof

        audit, controls = None, {}
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(verify_action, action, runtime) for action, runtime in runtimes.items()]
            for task in as_completed(tasks):
                action, refusal, proof = task.result()
                controls[action] = refusal
                if proof:
                    audit = proof
                print(f"Gitless Opole programme {action} passed", file=sys.stderr, flush=True)
    require(audit is not None and not stage.exists() and all(digest(src) == h for src, h in files.items()),
            "removed temporary stage and kept input bytes")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "wrong_pin_controls": controls, "source_files": len(files), "logical_bytes": size,
            "payload_bytes_copied": 0, "gitless": True, "temporary_export_removed": True, "denial_probes_per_process": 6,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    result = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(result, sort_keys=True, indent=2))
