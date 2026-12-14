"""Strict shared records and immutable bindings; no law optimizer."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'ae05/load-rate-law/1.0.0'
SOURCE = OWNER / 'successors/delamination-block-v1/source'
NAMES = ['ExpDataT11B05DEM01.txt', 'ExpDataT12B02DEM02.txt']
PLAN = OWNER / 'successors/delamination-methods-v1/schedule.json'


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
    if isinstance(v, (list, tuple)):
        return list(map(pack, v))
    return v


def encoded(v):
    return (json.dumps(pack(v), sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def write(path, v):
    raw = encoded(v)
    assert len(raw) <= 4194304
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)


def checked(pin):
    assert sha(HERE / 'freeze.json') == pin
    for base, items in [(HERE, load(HERE / 'freeze.json')['files_sha256']), (OWNER, load(HERE / 'source-binding.json')['owner_files'])]:
        for n, h in items.items():
            path = base / n
            assert not Path(n).is_absolute() and '..' not in Path(n).parts
            assert not path.is_symlink() and path.resolve().is_relative_to(base) and sha(path) == h, n
    return load(HERE / 'protocol.json')
