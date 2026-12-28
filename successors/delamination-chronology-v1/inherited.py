"""Explicitly shared, hash-pinned parent parsers, estimators and score primitives."""
import hashlib
from pathlib import Path
import sys
import types

PARENT=Path(__file__).resolve().parents[1]/'delamination-block-v1'
PINS={'block_records.py':'52395b7b2b6f0d8c0bd51a73e22f2adbbf799bb58e7ac3b55b3827851a335a65',
    'block_model.py':'1d3883c7467d14b596a8894689e956399ee3f979d8bfd86c3f7190fd1a66a354',
    'block_audit.py':'52521352a7240c6244e0fc5713bd49b590d23c86e32ec62bb2abe3822ba5b08f',
    'block_totals.py':'5705f8ec33a5ab08b119860aa4f6603e8949c42cb944a3845170130b0d25fd09'}

def module(name,filename):
    path=PARENT/filename; raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[filename]: raise ValueError('pinned inherited source differs:'+filename)
    if name in sys.modules:
        result=sys.modules[name]
        if Path(result.__file__).resolve()!=path: raise ValueError('inherited module origin differs:'+name)
        return result
    result=types.ModuleType(name); result.__file__=str(path); sys.modules[name]=result
    exec(compile(raw,str(path),'exec'),result.__dict__); return result
def shared():
    return module('block_records','block_records.py'),module('block_totals','block_totals.py')
def primary():
    shared(); return module('_chronology_parent_primary','block_model.py')
def secondary():
    shared(); return module('_chronology_parent_secondary','block_audit.py')
