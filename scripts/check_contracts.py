"""Existing FND-01 validator is optional, used read-only without installation."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from study import ROOT,read


def check(repo):
    sys.path.insert(0,str(repo.resolve()/"src"))
    from research_contracts import validate,validate_bundle
    count=0
    for p in sorted((ROOT/"results/contracts").glob("*.json")):
        if p.name=="bundle.json":continue
        kind="artifact" if p.name.endswith(".artifact.json") else "result" if p.name.endswith(".result.json") else p.stem
        errors=validate(json.loads(p.read_text()),kind,root=ROOT)
        if errors:raise ValueError((p.name,errors))
        count+=1
    bundle=read("results/contracts/bundle.json")
    errors=validate_bundle(bundle,root=ROOT)
    if errors:raise ValueError(errors)
    artifact=read("results/contracts/histories.artifact.json")
    bad=deepcopy(artifact);bad["payload_sha256"]="0"*64
    assert validate(bad,"artifact",root=ROOT)
    bad=deepcopy(artifact);bad["payload_path"]="../escape.json"
    assert validate(bad,"artifact",root=ROOT)
    bad=deepcopy(bundle);bad["result"]["arm_id"]="unknown"
    assert validate_bundle(bad,root=ROOT)
    return {"envelopes":count,"linked_bundle":"PASS","tamper_rejections":3,"fresh_installation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--contracts-repo",type=Path,required=True)
    print(json.dumps(check(p.parse_args().contracts_repo),indent=2))
