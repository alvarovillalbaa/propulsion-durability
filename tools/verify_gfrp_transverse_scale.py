"""Verify the continuous scale bounds in a network-denied Gitless export."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as Q
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/gfrp-front-transverse-scale-v1"


def audit_case(freeze_pin, study_pin, window, scale):
    sys.path.insert(0, str(STUDY))
    import run_scale
    from audit_scale import audit

    plan, old, science, frames, previous, method = run_scale.bind()
    freeze, result = run_scale.FREEZE, run_scale.RESULT
    require(digest(freeze) == freeze_pin and read(freeze) == method, "pinned transverse scale method")
    marker = {"study": method["study"], "freeze_sha256": freeze_pin}
    require(digest(result) == study_pin and read(result.with_name("first-attempt.json")) == marker,
            "pinned transverse scale outcome")
    saved = read(result)
    require(set(saved["windows"]) == set(old["shape_windows_mm"])
            and all(set(cases) == set(plan["independent_scale_error_halfwidths"]) for cases in saved["windows"].values()),
            "complete set of archived scale comparisons")
    partition = saved | {"windows": {window: {scale: saved["windows"][window][scale]}}}
    proof = audit(plan | {"independent_scale_error_halfwidths": [scale]},
                  old | {"shape_windows_mm": {window: old["shape_windows_mm"][window]}},
                  science, frames, previous, partition, marker)
    return proof | {"comparison": [window, scale], "study_sha256": study_pin}


def verify(freeze_pin, study_pin, runtimes):
    freeze, result = STUDY / "freeze.json", STUDY / "results/study.json"
    require(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned scale results")
    method = read(freeze)
    paths = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    for path in (Path(__file__).resolve(), result.with_name("first-attempt.json")):
        paths[path] = digest(path)
    paths.update({freeze: freeze_pin, result: study_pin})
    size = sum(path.stat().st_size for path in paths)
    require(size < 8 * 1024**2, "bounded hardlinked input stage")
    entry = str((STUDY / "run_scale.py").relative_to(OWNER))
    audit_entry = str(Path(__file__).resolve().relative_to(OWNER))
    comparisons = [(window, label) for window, arms in read(result)["windows"].items() for label in arms]
    with TemporaryDirectory(prefix="ae05-transverse-scale-proof-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in paths.items():
            path = src.relative_to(OWNER)
            require(src.resolve() == src and ".git" not in path.parts and digest(src) == pin, "confined verified input")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "same staged input bytes")
        require(not any(stage.rglob(".git")), "Gitless source stage")

        def action(name, freeze_arg=freeze_pin, study_arg=study_pin):
            cmd = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, name,
                   "--freeze-sha256", freeze_arg, "--study-sha256", study_arg]
            return subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=1800)

        def verify_partition(comparison):
            cmd = [runtimes["audit"], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), audit_entry,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin, "--case", *comparison]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=1800)
            require(got.returncode == 0, got.stderr)
            proof = json.loads(got.stdout)
            require(proof["status"] == "PASS" and proof["comparison"] == list(comparison)
                    and proof["study_sha256"] == study_pin, "exact independent partition")
            return proof

        with ThreadPoolExecutor(max_workers=6) as pool:
            replaying = pool.submit(action, "replay")
            independent = list(pool.map(verify_partition, comparisons))
            replay = replaying.result()
        require(replay.returncode == 0, replay.stderr)
        counts = Counter()
        for proof in independent:
            counts.update(proof["counts"])
        processed_rows = {p["processed_profile_rows"] for p in independent}
        require(len(processed_rows) == 1 and counts["scale_cases"] == len(comparisons), "complete audited partitions")
        audit = {"status": "PASS", "processed_profile_rows": processed_rows.pop(),
                 "study_sha256": study_pin, "counts": dict(counts)}
        require(replay.stdout.strip() == audit["study_sha256"] == study_pin and audit["status"] == "PASS",
                "byte-identical scale replay and independent proof")
        wrong_method = action("replay", freeze_arg="0"*64)
        wrong_study = action("audit", study_arg="0"*64)
        require(wrong_method.returncode != 0 and "pinned transverse scale method" in wrong_method.stderr
                and wrong_study.returncode != 0 and "pinned transverse scale outcome" in wrong_study.stderr,
                "incorrect method and study pins refused")

        staged = stage / result.relative_to(OWNER)
        edited = read(staged)
        cells = edited["windows"]["full"]["0"]["transition_cell_lower_bounds_mm"]
        first = next(iter(cells))
        cells[first] = str(Q(cells[first]) + 1)
        staged.unlink()
        staged.write_text(json.dumps(edited), encoding="utf-8")
        fake = action("audit", study_arg=digest(staged))
        require(fake.returncode != 0 and "independent raw-profile cell chord bound" in fake.stderr,
                "incorrect chord lower bound rejected with valid digest")
    require(not stage.exists() and all(digest(src) == pin for src, pin in paths.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "gitless": True, "source_files": len(paths),
            "logical_source_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
            "denial_probes_per_process": 6, "negative_controls": {"wrong_pins": 2, "rehashed_false_cell_bound": 1},
            "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in paths.items()},
            "runtimes": {name: subprocess.check_output([p, "--version"], text=True).strip()
                         for name, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python")
    cli.add_argument("--audit-python", default=sys.executable)
    cli.add_argument("--case", nargs=2)
    args = cli.parse_args()
    if args.case:
        output = audit_case(args.freeze_sha256, args.study_sha256, *args.case)
    else:
        if not args.replay_python:
            cli.error("--replay-python is required for verification")
        output = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(output, sort_keys=True, indent=2))
