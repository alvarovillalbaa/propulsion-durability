"""Strict shared serialization and immutable bindings; no timing solver."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'ae05/block-timing/1.0.0'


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


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(encoded(value))


def checked(pin):
    assert sha(HERE / 'freeze.json') == pin, 'external freeze pin'
    for base, items in [(HERE, load(HERE / 'freeze.json')['files_sha256']),
            (OWNER, load(HERE / 'source-binding.json')['owner_files'])]:
        for name, h in items.items():
            p = base / name
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            assert not p.is_symlink() and p.resolve().is_relative_to(base) and sha(p) == h, name
    return load(HERE / 'protocol.json')


def numeric_digest(rows):
    return hashlib.sha256(encoded([[str(v) for v in r] for r in rows])).hexdigest()
