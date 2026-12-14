"""Bind the frozen numerical result and independently audit its dyadic probes."""

import argparse
from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
NUMERIC = HERE.with_name("gfrp-axial-scale-v1.0.2")
OUT = HERE/"results"
FREEZE = HERE/"freeze.json"
METHOD = ("README.md","protocol.json","run_audit.py","tests/test_decoder.py")

sys.path.insert(0,str(NUMERIC))
import run_scale as captured
from run_scale import claim,digest,encode,need,read


def decode(key,radius):
    name,frames,coordinates,mode = key.split("|")
    cycles = tuple(map(int,frames.split("/")))
    parts = coordinates.split("/")
    need(mode in ("independent","common") and radius>0,"valid registered shift mode and radius")

    def splits(index,remaining):
        if not remaining:
            if index==len(parts):
                yield ()
            return
        for width in (1,2):
            end = index+width
            if end>len(parts):
                continue
            token = "/".join(parts[index:end])
            try:
                value = Q(token)
            except (ValueError,ZeroDivisionError):
                continue
            unit = (value/radius).denominator
            if str(value)==token and abs(value)<=radius and unit&(unit-1)==0:
                for tail in splits(end,remaining-1):
                    yield (value,*tail)

    found = list(splits(0,len(cycles)))
    need(len(found)==1,"unique canonical dyadic translation key")
    return name,cycles,found[0],mode=="common"


def bind():
    protocol = read(HERE/"protocol.json")
    inputs,freeze = captured.bind()
    mark = captured.admission(freeze,protocol["numeric_freeze_sha256"])
    value = captured.saved_result(mark,protocol["numeric_study_sha256"])
    refused=NUMERIC/"results/audit-failure.json"
    need(digest(refused)==protocol["refused_audit_sha256"] and
         read(refused)["study_sha256"]==protocol["numeric_study_sha256"] and
         inputs[1][3]==Q(protocol["shift_radius_mm"]),"same rejected reader and shift domain")
    successor = {"audit":protocol["audit"],"numeric_study_sha256":protocol["numeric_study_sha256"],
                 "rejected_audit_sha256":protocol["refused_audit_sha256"],
                 "files_sha256":{p:digest(HERE/p) for p in METHOD}}
    return inputs,value,Q(protocol["shift_radius_mm"]),successor


def independently_check(inputs,value,radius):
    spec=importlib.util.spec_from_file_location("_axial_scale_independent_auditor",NUMERIC/"audit_scale.py")
    auditor=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(auditor)
    for key in value["probes"]:
        name,cycles,shifts,common=decode(key,radius)
        need(captured.probe_id(name,cycles,shifts,common)==key,"canonical decoded probe round trip")
    auditor.decode = lambda key: decode(key,radius)
    return auditor.audit(inputs,value)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--audit-sha256")
    args=cli.parse_args()
    inputs,value,radius,freeze=bind()
    if args.action=="seal":
        need(not OUT.exists(),"fresh audit successor")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    pin=args.freeze_sha256
    need(digest(FREEZE)==pin and read(FREEZE)==freeze,"externally pinned audit correction")
    marker={"audit":freeze["audit"],"freeze_sha256":pin,"exclusive_first_attempt":True}
    path=OUT/"audit.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",marker)
    else:
        need(read(OUT/"first-attempt.json")==marker and digest(path)==args.audit_sha256,
             "externally pinned independent audit result")
    report=independently_check(inputs,value,radius)|{"study_sha256":freeze["numeric_study_sha256"],**marker}
    if args.action=="capture":
        claim(path,report)
    else:
        need(encode(report)==path.read_bytes(),"byte-identical independent audit replay")
    print(digest(path))


if __name__=="__main__":
    main()
