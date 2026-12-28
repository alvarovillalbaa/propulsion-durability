"""Reconstruct and verify the canonical report from the frozen scientific producer."""
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SCIENCE = HERE.parent/'rate-sharing-v1.0.1'
SCIENCE_PIN = 'ffcb855d04d6f49a0df22efcb5962403c44e07207c59b86fb31f4594e6ad335e'
VERSION = 'ae05/rate-sharing/1.0.2'
ARCHIVE = 'full-study.json.gz'
sys.path.insert(0, str(SCIENCE))
import record


def checked(pin):
    freeze = HERE/'freeze.json'
    assert record.sha(freeze) == pin
    sealed = record.load(freeze)
    assert sealed['version'] == VERSION and sealed['before_first_complete_matrix']
    for scope, files in [(HERE, sealed['files_sha256']),
                         (OWNER, record.load(HERE/'source-binding.json')['owner_files'])]:
        for name, digest in files.items():
            assert record.sha(record.child(scope, name)) == digest, name
    protocol = record.load(HERE/'protocol.json')
    assert protocol['version'] == VERSION and protocol['scientific_freeze_sha256'] == SCIENCE_PIN
    assert protocol['new_basis_discovery'] is False
    return protocol, record.checked(SCIENCE_PIN)


def encode_full(report, protocol):
    raw = record.encoded(report)
    assert len(raw) <= protocol['canonical_bytes_limit']
    stream = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=stream, mode='wb', mtime=0) as archive:
        archive.write(raw)
    compressed = stream.getvalue()
    assert len(compressed) <= protocol['gzip_bytes_limit']
    return compressed, {'path': ARCHIVE, 'canonical_bytes': len(raw), 'gzip_bytes': len(compressed),
                        'canonical_sha256': sha256(raw).hexdigest(), 'gzip_sha256': sha256(compressed).hexdigest()}


def read_full(directory, manifest, protocol):
    assert manifest['path'] == ARCHIVE
    path = record.child(directory, ARCHIVE)
    with path.open('rb') as stream:
        compressed = stream.read(protocol['gzip_bytes_limit']+1)
    assert len(compressed) == manifest['gzip_bytes'] <= protocol['gzip_bytes_limit']
    assert sha256(compressed).hexdigest() == manifest['gzip_sha256']
    with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode='rb') as archive:
        raw = archive.read(protocol['canonical_bytes_limit']+1)
    assert len(raw) == manifest['canonical_bytes'] <= protocol['canonical_bytes_limit']
    assert sha256(raw).hexdigest() == manifest['canonical_sha256']
    decoded = json.loads(raw)
    assert record.encoded(decoded) == raw
    return decoded, raw


def summarize(report, pin, manifest):
    assert report['version'] == record.VERSION and report['freeze_sha256'] == SCIENCE_PIN
    keys = ('status', 'parent_pins', 'source_manifest', 'slot_ledger', 'units', 'limits',
            'physical_validation', 'operating_authority', 'new_measurements', 'counts')
    return {**{key: report[key] for key in keys}, 'version': VERSION, 'freeze_sha256': pin,
            'scientific_freeze_sha256': SCIENCE_PIN, 'full_report': manifest}
