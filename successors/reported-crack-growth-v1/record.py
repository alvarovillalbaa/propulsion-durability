"""Strict exclusive source-bound records for reported crack-coordinate intake."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]; VERSION = 'ae05/reported-crack-growth/1.0.0'
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out: raise ValueError('duplicate JSON key')
            out[k] = v
        return out
    return json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def encoded(x): return (json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, obj):
    data = encoded(obj)
    if len(data) > 2097152: raise ValueError('bounded result')
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f: f.write(data)


def checked(pin):
    if sha(HERE/'freeze.json') != pin: raise ValueError('external freeze')
    for base, files in [(HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for n, h in files.items():
            p = base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p) != h: raise ValueError('frozen source/path:'+n)
    acq = load(HERE/'source/acquisition.json')
    if sha(HERE/acq['source_path']) != acq['source_sha256'] or sha(HERE/acq['text_path']) != acq['text_sha256']: raise ValueError('retained source integrity')
