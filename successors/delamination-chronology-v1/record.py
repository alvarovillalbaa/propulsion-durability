"""Bounded new records/tape; authenticated old source bodies reused in place."""
from fractions import Fraction as Q
import gzip
import hashlib
import json
from pathlib import Path
import inherited

HERE=Path(__file__).resolve().parent; OWNER=HERE.parents[1]; PARENT=inherited.PARENT
VERSION='ae05/delamination-chronology/1.0.0'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(raw): return hashlib.sha256(raw).hexdigest()
def strings(obj):
    if isinstance(obj,Q): return str(obj)
    if isinstance(obj,dict): return {k:strings(v) for k,v in obj.items()}
    return [strings(v) for v in obj] if isinstance(obj,(list,tuple)) else obj
def encoded(obj): return (json.dumps(strings(obj),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def decode(raw):
    def unique(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def load(path): return decode(path.read_bytes())
def exclusive(path,obj):
    raw=encoded(obj)
    if len(raw)>8388608: raise ValueError('8MiB report cap')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream: stream.write(raw)
def checked(pin):
    if sha(HERE/'freeze.json')!=pin: raise ValueError('external freeze differs')
    for base,mapping in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for name,h in mapping.items():
            p=Path(name); target=base/p
            if p.is_absolute() or '..' in p.parts or target.is_symlink() or not target.resolve().is_relative_to(base) or sha(target)!=h:
                raise ValueError('source identity/path differs:'+name)
    return load(HERE/'protocol.json')
def sources():
    old,_=inherited.shared(); intake,manifests=old.manifests(); report=old.load(PARENT/'results/study.json')
    raw,tapes=old.uncompressed(PARENT/'results/tape.json.gz')
    if report['status']!='PASS' or report['tape_sha256']!=digest(raw) or report['tape_bytes']!=len(raw): raise ValueError('legacy tape/report differs')
    return intake,manifests,report,tapes
def tape(obj,mode):
    raw=encoded(obj); path=HERE/'results/tape.json.gz'
    if len(raw)>8388608: raise ValueError('8MiB canonical tape cap')
    if mode=='capture':
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream: stream.write(gzip.compress(raw,compresslevel=9,mtime=0))
    else:
        with gzip.open(path,'rb') as stream: old=stream.read(8388609)
        if old!=raw: raise ValueError('exact logical tape replay differs')
    return {'path':'results/tape.json.gz','canonical_bytes':len(raw),'canonical_sha256':digest(raw),
        'gzip_bytes':path.stat().st_size,'gzip_sha256':sha(path)}
def read_tape(binding):
    if binding['path']!='results/tape.json.gz': raise ValueError('tape path differs')
    path=HERE/binding['path']
    if path.is_symlink() or sha(path)!=binding['gzip_sha256'] or path.stat().st_size!=binding['gzip_bytes']: raise ValueError('tape container differs')
    with gzip.open(path,'rb') as stream: raw=stream.read(8388609)
    if len(raw)>8388608 or len(raw)!=binding['canonical_bytes'] or digest(raw)!=binding['canonical_sha256']: raise ValueError('canonical tape differs')
    value=decode(raw)
    if encoded(value)!=raw: raise ValueError('tape canonical encoding differs')
    return value
