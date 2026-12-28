"""Immutable lineage and exact rational records; no prior predictor imported."""
from fractions import Fraction as Q
from functools import lru_cache
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER / 'successors/crack-prefix-v1'
INTAKE = OWNER / 'successors/reported-crack-growth-v1'
VERSION = 'ae05/surface-power-prefix/1.0.0'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    def pairs(items):
        d = {}
        for k, v in items:
            if k in d:
                raise ValueError('duplicate JSON key')
            d[k] = v
        return d
    return json.loads(Path(p).read_bytes(), object_pairs_hook=pairs, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def pack(x):
    if isinstance(x, Q):
        return str(x)
    if isinstance(x, dict):
        return {k: pack(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [pack(v) for v in x]
    return x


def encoded(x):
    return (json.dumps(pack(x), sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def write(p, obj):
    raw = encoded(obj)
    if len(raw) > 2097152:
        raise ValueError('2MiB report cap')
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(raw)


def checked(pin):
    if sha(HERE / 'freeze.json') != pin:
        raise ValueError('external freeze')
    for base, mapping in [(HERE, load(HERE / 'freeze.json')['files_sha256']), (OWNER, load(HERE / 'source-binding.json')['owner_files'])]:
        for name, h in mapping.items():
            p = base / name
            if Path(name).is_absolute() or '..' in Path(name).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p) != h:
                raise ValueError('frozen source/path:' + name)
    assert sha(INTAKE / 'results/study.json') == '97744ac9ac3c49aee3f45b4b94bf7f82dbfdf7802fc3224b7e2b8652f55a2894'
    return load(HERE / 'protocol.json')


def parent_rows():
    return load(INTAKE / 'results/study.json')['rows']


@lru_cache(maxsize=1)
def inherited_score_audit():
    def module(name, path):
        spec = importlib.util.spec_from_file_location(name, path)
        obj = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(obj)
        return obj
    old_record = module('_power_parent_record', PARENT / 'record.py')
    previous = sys.modules.get('record')
    sys.modules['record'] = old_record
    try:
        result = module('_power_parent_audit', PARENT / 'audit.py')
    finally:
        if previous is None:
            del sys.modules['record']
        else:
            sys.modules['record'] = previous
    return result
