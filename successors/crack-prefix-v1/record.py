"""Strict exclusive records with frozen predecessor bindings."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];VERSION='ae05/crack-prefix/1.0.0'
PARENT=OWNER/'successors/reported-crack-growth-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(path):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(Path(path).read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))


def encoded(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def write(path,obj):
    b=encoded(obj)
    if len(b)>2097152:raise ValueError('bounded report')
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)


def checked(pin):
    if sha(HERE/'freeze.json')!=pin:raise ValueError('external freeze')
    for base,files in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in files.items():
            p=base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p)!=h:raise ValueError('frozen source/path:'+n)


def parent_rows():
    p=PARENT/'results/study.json'
    if sha(p)!='97744ac9ac3c49aee3f45b4b94bf7f82dbfdf7802fc3224b7e2b8652f55a2894':raise ValueError('parent intake binding')
    return load(p)['rows']
