"""Replay and audit frozen GFRP front studies in a linked Gitless export."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require


def verify(version, freeze_pin, study_pin, runtimes):
    study = OWNER / "successors" / version
    freeze, result = study / "freeze.json", study / "results/study.json"
    require(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned front projection inputs")
    method = read(freeze)
    sources = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    sources.update({study / name: pin for name, pin in method["files_sha256"].items()})
    verifier = Path(__file__).resolve()
    for path in (result.with_name("first-attempt.json"), verifier, verifier.with_name("verify_common_scale_export.py")):
        sources[path] = digest(path)
    sources.update({freeze: freeze_pin, result: study_pin})
    size = sum(path.stat().st_size for path in sources)
    require(size < 10 * 1024**2, "bounded linked export")
    entry = str((study / "run_front.py").relative_to(OWNER))
    with TemporaryDirectory(prefix="ae05-front-verification-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in sources.items():
            path = src.relative_to(OWNER)
            require(src.resolve() == src and ".git" not in path.parts and digest(src) == pin, "confined original bytes")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "matching staged bytes")
        require(not any(stage.rglob(".git")), "Gitless export")

        def action(name):
            cmd = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, name,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            require(got.returncode == 0, got.stderr)
            cmd[-3 if name == "replay" else -1] = "0" * 64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned front projection" in bad.stderr, "incorrect pin refused")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, raw = pool.map(action, ("replay", "audit"))
    audit = json.loads(raw)
    require(replay == audit["study_sha256"] == study_pin and audit["status"] == "PASS", "exact replay and audit")
    require(not stage.exists() and all(digest(src) == pin for src, pin in sources.items()), "export removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "gitless": True, "source_files": len(sources), "logical_source_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True, "denial_probes_per_process": 6,
            "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in sources.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version", choices=("gfrp-front-projection-v1", "gfrp-front-projection-v1.0.1"), required=True)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.version, args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
