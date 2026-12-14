"""Pinned closed-gap evidence and small exact records; no optimizer."""
from contextlib import contextmanager
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER/'successors/continuous-growth-v1'
VERSION = 'ae05/open-gap/1.0.0'
PINS = {'freeze.json': '62f648cbbb67d4cb6d99ebe6ef816e1d15594e37300b576a4d3006efc881cfc4',
        'results/study.json': 'e3cfd31a53120c40c6686f18cefea9f330aebaed8207552ea0dc4486bcd53a6e',
        'results/audit.json': '27d1c97401a5e906c464194e59c528eb793d31d01ad74c818c4da6438eda4869'}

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

def write(path, v):
    raw = encoded(v)
    assert len(raw) <= 4194304
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)

def module(label, path):
    spec = importlib.util.spec_from_file_location(label, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

@contextmanager
def old_modules():
    """Keep the pinned ancestor's import alias through its nested reader calls."""
    previous = sys.modules.get('record')
    old = module('_open_old_record', PARENT/'record.py')
    sys.modules['record'] = old
    try:
        yield old
    finally:
        if previous is None:
            sys.modules.pop('record', None)
        else:
            sys.modules['record'] = previous

def sources(lexical=False):
    with old_modules() as old:
        m = old.module('_open_old_reader', PARENT/('audit.py' if lexical else 'sources.py'))
        return m.read_sources() if lexical else m.cohort()

def ancestor(name):
    with old_modules() as old:
        return old.module('_open_ancestor_'+name, PARENT/(name+'.py'))

def parent():
    for name, pin in PINS.items():
        assert sha(PARENT/name) == pin, name
    d, a = load(PARENT/'results/study.json'), load(PARENT/'results/audit.json')
    assert d['status'] == a['status'] == 'PASS' and a['study_sha256'] == PINS['results/study.json']
    assert len(d['cases']) == 4
    return d

def checked(pin):
    assert sha(HERE/'freeze.json') == pin
    for base, bindings in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                           (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, expected in bindings.items():
            p = Path(name)
            assert not p.is_absolute() and '..' not in p.parts
            path = base/name
            assert not path.is_symlink() and path.resolve().is_relative_to(base)
            assert sha(path) == expected, name
    return load(HERE/'protocol.json')
