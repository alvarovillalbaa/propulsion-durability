"""Bounded immutable records and source manifests; no rate estimator."""
from fractions import Fraction as Q
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'ae05/delamination-block/1.0.0'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def decode(raw):
    def unique(items):
        answer = {}
        for key, value in items:
            if key in answer:
                raise ValueError('duplicate JSON key')
            answer[key] = value
        return answer
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def load(path):
    return decode(Path(path).read_bytes())


def pack(value):
    if isinstance(value, Q):
        return str(value)
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [pack(v) for v in value]
    return value


def encoded(value):
    return (json.dumps(pack(value), sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, value):
    raw = encoded(value)
    assert len(raw) <= 4194304
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('xb') as stream:
        stream.write(raw)


def compressed(path, raw):
    assert len(raw) <= 8388608
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode='wb', filename='', mtime=0) as stream:
        stream.write(raw)
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('xb') as stream:
        stream.write(buffer.getvalue())


def uncompressed(path):
    with gzip.open(path, 'rb') as stream:
        raw = stream.read(8388609)
    assert len(raw) <= 8388608
    return raw, decode(raw)


def checked(pin):
    assert sha(HERE/'freeze.json') == pin, 'external freeze'
    for base, files in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                        (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, expected in files.items():
            path = base/name
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            assert not path.is_symlink() and path.resolve().is_relative_to(base) and sha(path) == expected, name
    return load(HERE/'protocol.json')


def manifests():
    intake = load(HERE/'source/acquisition.json')
    metadata = load(HERE/'source/snapshot-v1')
    listing = load(HERE/'source/files-v1')
    plan = load(HERE/'data-request-plan.json')
    assert intake['status'] == 'PASS' and metadata['id'] == 'gj69dy4pcp' and metadata['version'] == 1
    assert metadata['doi'] == intake['dataset'] == '10.17632/gj69dy4pcp.1'
    assert metadata['licence']['short_name'] == 'CC BY 4.0' and intake['publisher_hashes_matched'] == 3
    assert sha(HERE/'source/snapshot-v1') == intake['metadata_sha256'] and sha(HERE/'source/files-v1') == intake['file_listing_sha256']
    for item in plan['files']:
        published = next(x for x in listing if x['id'] == item['file_id'])
        path = HERE/'source'/item['local']
        assert path.stat().st_size == item['bytes'] == published['size']
        assert sha(path) == item['sha256'] == published['content_details']['sha256_hash']
    return intake, plan['files'][1:]
