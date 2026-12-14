"""Exclusive bounded evidence and in-place source/chronology identities."""
from fractions import Fraction as Q
import gzip
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent; OWNER=HERE.parents[1]; PARENT=OWNER/'successors/delamination-chronology-v1'
VERSION='ae05/coordinate-order/1.0.0'
PINS={'freeze.json':'4e3e79ea1ee5a2ef5b85313ed4378c3851a48413bc8c2eec157d95e72d6d0a88',
 'inherited.py':'9cb2e7142ba6ad8067031737e400d8b422e16def804ba5a9e4a6cf8b09e5db12',
 'results/study.json':'968519e0447f65b63167e6a79462abee694dd3b674d8415dd707d805e4219e99',
 'results/audit.json':'8f5bbc8d64ef0a7e63ae25a2e5e827bdb662eb6a0b86200d9cb22dd579992a15'}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):
    if isinstance(x,Q): return str(x)
    if isinstance(x,dict): return {k:pack(v) for k,v in x.items()}
    return [pack(v) for v in x] if isinstance(x,(tuple,list)) else x
def encoded(x): return (json.dumps(pack(x),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(x): return hashlib.sha256(encoded(x)).hexdigest()
def decode(raw):
    def unique(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def load(p): return decode(p.read_bytes())
def write(p,x):
    raw=encoded(x)
    if len(raw)>4194304: raise ValueError('4MiB report cap')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as stream: stream.write(raw)
def read_binding(base,b,cap=8388608):
    path=base/b['path']
    if b['path']!='results/tape.json.gz' or path.is_symlink() or sha(path)!=b['gzip_sha256'] or path.stat().st_size!=b['gzip_bytes']: raise ValueError('tape container identity')
    with gzip.open(path,'rb') as stream: raw=stream.read(cap+1)
    if len(raw)>cap or len(raw)!=b['canonical_bytes'] or hashlib.sha256(raw).hexdigest()!=b['canonical_sha256']: raise ValueError('canonical tape identity')
    value=decode(raw)
    if encoded(value)!=raw: raise ValueError('noncanonical tape')
    return value
def parent():
    for n,h in PINS.items():
        if sha(PARENT/n)!=h: raise ValueError('parent identity:'+n)
    s,a=load(PARENT/'results/study.json'),load(PARENT/'results/audit.json')
    if s['status']!=a['status'] or s['status']!='PASS' or a['study_sha256']!=PINS['results/study.json']: raise ValueError('parent audit binding')
    tape=read_binding(PARENT,s['tape'])
    return s,{r['record_id']:r['rows'] for r in tape}
def checked(pin):
    if sha(HERE/'freeze.json')!=pin: raise ValueError('external freeze identity')
    for base,mapping in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in mapping.items():
            p=base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p)!=h: raise ValueError('bound source/path:'+n)
    return load(HERE/'protocol.json')
def tape(x,mode):
    raw=encoded(x); path=HERE/'results/tape.json.gz'
    if len(raw)>8388608: raise ValueError('8MiB canonical tape cap')
    if mode=='capture':
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream: stream.write(gzip.compress(raw,mtime=0))
    else:
        with gzip.open(path,'rb') as stream: prior=stream.read(8388609)
        if prior!=raw: raise ValueError('logical tape replay differs')
    return {'path':'results/tape.json.gz','canonical_bytes':len(raw),'canonical_sha256':hashlib.sha256(raw).hexdigest(),'gzip_bytes':path.stat().st_size,'gzip_sha256':sha(path)}
