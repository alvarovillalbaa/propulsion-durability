"""Authenticate the prior single-record optima and original specimen observations."""

from functools import cache
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'load-curvature-v1'


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


@cache
def parent():
    sys.path.insert(0,str(PARENT))
    try:
        return importlib.import_module('record')
    finally:
        sys.path.remove(str(PARENT))


def checked(pin):
    path = HERE/'freeze.json'
    if sha(path)!=pin:
        raise ValueError('study freeze identity')
    freeze = json.loads(path.read_bytes())
    for base, files in ((HERE,freeze['files_sha256']),(OWNER,freeze['source_files_sha256'])):
        for name, wanted in files.items():
            if sha(base/name)!=wanted:
                raise ValueError(f'changed frozen input: {name}')
    protocol = json.loads((HERE/'protocol.json').read_bytes())
    if protocol['version']!=freeze['version'] or protocol['source_files_sha256']!=freeze['source_files_sha256']:
        raise ValueError('frozen protocol mismatch')
    return protocol


def inputs(p, lexical=False):
    old = parent()
    source_pin = p['source_files_sha256']['successors/load-curvature-v1/freeze.json']
    earlier = old.checked(source_pin)
    study,audit = [old.load(PARENT/'results'/f'{name}.json') for name in ('study','audit')]
    if (study['status']!=audit['status'] or audit['status']!='PASS' or
            study['counts']!=audit['counts'] or audit['study_sha256']!=sha(PARENT/'results/study.json')):
        raise ValueError('unaccepted earlier curvature result')
    specs,ordered,manifest,ledger,blocks = old.source(earlier,lexical=lexical)
    if old.pack(manifest)!=study['source_manifest'] or ledger!=study['slot_ledger']:
        raise ValueError('input clock or censoring discrepancy')
    by_name = sorted({b['record'] for b in blocks})
    if len(by_name)!=2 or set(p['shapes'])!={'ordered',*earlier['shapes']} or earlier['margins']!=p['margins']:
        raise ValueError('shape, specimen or margin scope')
    single = {(margin,'ordered',scope.split(':')[0]):v for (margin,scope),v in ordered.items()
              if scope.split(':')[0] in by_name}
    single.update({(v['margin'],v['shape'],v['scope'].split(':')[0]):v for v in study['cases']
                   if v['scope'].split(':')[0] in by_name})
    if len(single)!=p['expected_cases']:
        raise ValueError('incomplete prior single-specimen fits')
    return by_name,single,manifest,ledger,blocks,specs[old.SHARED]
