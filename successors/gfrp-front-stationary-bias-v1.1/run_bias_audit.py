"""Read the selected two-specimen archive in the stationary-bias audit."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("gfrp-front-stationary-bias-v1")
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results/study.json"

sys.path.insert(0,str(PREVIOUS))
import run_static_bias as first
from run_static_bias import claim, digest, encoded, load, require


def bind():
    plan = load(HERE / "protocol.json")
    *inputs,method = first.bind()
    attempt = first.RESULT.with_name("first-attempt.json")
    disposition = first.RESULT.with_name("audit-disposition.json")
    freeze_pin,study_pin = plan["previous_freeze_sha256"],plan["previous_study_sha256"]
    stopped = load(disposition)
    require(load(first.FREEZE)==method and digest(first.FREEZE)==freeze_pin and digest(first.RESULT)==study_pin and
            load(attempt)=={"study":method["study"],"freeze_sha256":freeze_pin} and
            stopped["freeze_sha256"]==freeze_pin and stopped["study_sha256"]==study_pin and
            stopped["status"]=="audit_rejected_before_numeric_checks", "preserved first stationary bias outcome and audit failure")
    sources = method["source_sha256"] | {str((PREVIOUS / path).relative_to(OWNER)):pin for path,pin in method["files_sha256"].items()}
    sources.update({str(p.relative_to(OWNER)):digest(p) for p in (first.FREEZE,first.RESULT,attempt,disposition)})
    files = ("README.md","protocol.json","run_bias_audit.py")
    frozen = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in files}}
    return inputs,load(first.RESULT),frozen


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs,previous,method = bind()
    if args.action == "seal":
        require(not RESULT.parent.exists(), "fresh corrected stationary-bias audit")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE)==method and digest(FREEZE)==args.freeze_sha256, "pinned GFRP stationary bias method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    attempt = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(attempt,marker)
        result = first.build(*inputs,marker)
        require(encoded(result)==encoded(previous | marker), "numerical identity with the prior capture")
        claim(RESULT,result)
        print(digest(RESULT))
        return
    require(load(attempt)==marker and digest(RESULT)==args.study_sha256, "pinned GFRP stationary bias result")
    if args.action == "replay":
        require(encoded(first.build(*inputs,marker)) == encoded(previous | marker) == RESULT.read_bytes(), "same captured stationary bias bytes")
        print(digest(RESULT))
    else:
        from audit_static_bias import audit
        plan,settings,history_plan,_,frames,baseline = inputs
        # The calculation reads the general archive; the audit reader needs the narrower specimen roster.
        checked = audit(plan,settings,history_plan,history_plan,frames,baseline,load(RESULT),marker)
        sys.stdout.buffer.write(encoded(checked | {"study_sha256":digest(RESULT)}))


if __name__ == "__main__":
    main()
