"""Capture or replay the frozen donor scan using the exact integer recurrence."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent/'delamination-donor-corners-v1'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('capture','replay'))
    parser.add_argument('--freeze-sha256',required=True)
    args = parser.parse_args()
    freeze=(HERE/'freeze.json').read_bytes()
    plan=json.loads((HERE/'protocol.json').read_bytes())
    manifest=json.loads(freeze)
    assert sha(freeze)==args.freeze_sha256 and manifest['version']==plan['version']
    for file,hash_ in manifest['files_sha256'].items():
        assert sha((HERE/file).read_bytes())==hash_
    integer=ORIGINAL/'verify_integer.py'
    assert sha(integer.read_bytes())==plan['integer_solver_sha256']
    assert sha((ORIGINAL/'freeze.json').read_bytes())==plan['design_freeze_sha256']
    stopped=json.loads((ORIGINAL/'results/reference-interruption.json').read_bytes())
    assert stopped['exit_code']==130 and not stopped['study_result_written']
    output=subprocess.check_output([sys.executable,'-B',integer,'--provisional'],timeout=180)
    header,study=output.split(b'\n',1)
    result=json.loads(header)
    assert result['status']=='PASS' and result['freeze_sha256']==plan['design_freeze_sha256']
    assert result['sha256']==sha(study)==plan['known_result_sha256']
    destination=HERE/'results/study.json'
    if args.action=='capture':
        destination.parent.mkdir()
        with destination.open('xb') as file:
            file.write(study)
    else:
        assert destination.read_bytes()==study
    print(json.dumps({'status':'PASS','execution_freeze_sha256':args.freeze_sha256,'study_sha256':sha(study)}))


if __name__=='__main__':
    main()
