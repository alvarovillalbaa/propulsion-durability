"""Strict,exclusive bounded source records."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]; VERSION = 'ae05/nist-raw-reconciliation/1.0.0'
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def loads(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result: raise ValueError('duplicate JSON key')
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda s: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
def load(path): return loads(Path(path).read_bytes())
def encoded(value): return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()
def write(path, value):
    raw = encoded(value)
    if len(raw) > 4194304: raise ValueError('bounded report cap')
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream: stream.write(raw)
def checked(pin):
    if sha(HERE/'freeze.json') != pin: raise ValueError('external source-reconciliation freeze')
    for base, files in ((HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])):
        for n, h in files.items():
            p = base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p) != h: raise ValueError('source drift or path escape:'+n)
    return load(HERE/'protocol.json')
