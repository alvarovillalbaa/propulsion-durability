"""Strict source identities and certificate records; no continuity optimizer."""
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'ae05/continuous-growth/1.0.0'
PARENT = OWNER/'successors/load-rate-law-v1'
SOURCE = OWNER/'successors/delamination-block-v1/source'
NAMES = ['ExpDataT11B05DEM01.txt', 'ExpDataT12B02DEM02.txt']
PLAN = OWNER/'successors/delamination-methods-v1/schedule.json'
PINS = {'successors/load-rate-law-v1/results/study.json': '3b6b1ac2629990729ccb6c1460e18ea3f7bd3fbf1e5a1d53c2aa4f6138234a4d',
    'successors/load-rate-law-v1/results/audit.json': '53c7798e8e8c1ed6094a0a6fbead97a13e0f4ba649c8b4b960f400dc78350065'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def pairs(items):
        d = {}
        for k, v in items:
            if k in d:
                raise ValueError('duplicate JSON key')
            d[k] = v
        return d
    return json.loads(Path(path).read_bytes(), object_pairs_hook=pairs,
        parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))


def pack(v):
    if isinstance(v, F):
        return str(v)
    if isinstance(v, dict):
        return {k: pack(x) for k, x in v.items()}
    return list(map(pack, v)) if isinstance(v, (list, tuple)) else v


def encoded(v):
    return (json.dumps(pack(v), sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, obj):
    raw = encoded(obj)
    assert len(raw) <= 4194304
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)


def module(label, path):
    spec = importlib.util.spec_from_file_location(label, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def parent():
    for n, h in PINS.items():
        assert sha(OWNER/n) == h
    d = load(PARENT/'results/study.json')
    a = load(PARENT/'results/audit.json')
    assert d['status'] == a['status'] == 'PASS' and a['study_sha256'] == PINS['successors/load-rate-law-v1/results/study.json']
    assert len(d['cases']) == 57 and len(d['slot_ledger']) == 52
    return d


def checked(pin):
    assert sha(HERE/'freeze.json') == pin
    for base, files in [(HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for n, h in files.items():
            name, path = Path(n), base/n
            assert not name.is_absolute() and '..' not in name.parts and not path.is_symlink() and path.resolve().is_relative_to(base)
            assert sha(path) == h, n
    return load(HERE/'protocol.json')
