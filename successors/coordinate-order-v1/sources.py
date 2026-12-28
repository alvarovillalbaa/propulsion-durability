"""Pinned distinct source parsers and source bodies,reused without copying."""
import hashlib
import sys
import types
import record
def inherited():
    path=record.PARENT/'inherited.py'
    if record.sha(path)!=record.PINS['inherited.py']: raise ValueError('inherited adapter identity')
    name='_order_old_inherited'
    if name not in sys.modules:
        obj=types.ModuleType(name); obj.__file__=str(path); sys.modules[name]=obj
        exec(compile(path.read_bytes(),str(path),'exec'),obj.__dict__)
    return sys.modules[name]
def cohort(secondary=False):
    shared=inherited(); old,_=shared.shared(); intake,items=old.manifests()
    api=shared.secondary() if secondary else shared.primary(); result=[]
    for item in items:
        path=shared.PARENT/'source'/item['local']; raw=path.read_bytes()
        if secondary: rows,groups=api.parse(raw)
        else: rows=api.parse(raw); groups=list(api.blocks(rows))
        numeric=hashlib.sha256()
        for N,G,block,y,rate,ratio in rows: numeric.update(record.encoded([N,G,block,record.Q(y,10000),rate,ratio]))
        result.append({'record_id':item['local'],'raw_sha256':record.sha(path),'source_numeric_sha256':numeric.hexdigest(),'rows':rows,'groups':groups})
    return result
