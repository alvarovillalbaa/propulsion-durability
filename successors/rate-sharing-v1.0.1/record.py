"""Bind the accepted margin and closed-gap source endpoints."""
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FIRST_CAPTURE = HERE.parent/'rate-sharing-v1'
PARENT = HERE.parent/'switch-margin-v1'
VERSION = 'ae05/rate-sharing/1.0.1'
POOLED = 'pooled:record_continuous_ordered'
SHARED = 'pooled:shared_continuous_ordered'
PINS = {
    'freeze.json': 'c97a48b8aa9ea37a299f61f67092d4375b0c063330ed950970e4a6bb295db521',
    'results/study.json': 'e63a9f0e46dddb5a1d468f556bf9554c084c2c04d0517f7ecfe66dbfdd77f391',
    'results/audit.json': '3a56cfe64b7cdc2da44a32302e0d2e2a004f81b3cc21c1b52610ec51d0100922',
}


def module(label, path):
    spec = importlib.util.spec_from_file_location(label, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


old = module('_rate_sharing_margin_record', PARENT/'record.py')
load, sha, write, encoded, pack, child = old.load, old.sha, old.write, old.encoded, old.pack, old.child


def checked(pin):
    assert sha(HERE/'freeze.json') == pin
    d = load(HERE/'freeze.json')
    assert d['version'] == VERSION and d['before_first_complete_matrix'] is True
    for base, files in [(HERE, d['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, h in files.items():
            assert sha(child(base, name)) == h, name
    p = load(HERE/'protocol.json')
    assert sha(FIRST_CAPTURE/'freeze.json') == 'f32e229a18eff8c1c0a6d89935c33c4590b840ed8990820af290e5dcbfcfcdc6'
    assert p['version'] == VERSION and p['margins'] == ['0', '1/100', '1/10', '1/4', '1/2']
    assert p['source_rows'] == 16777 and p['observed_blocks'] == 46 and p['planned_slots'] == 52
    return p


def basis_stage(origin):
    assert origin in ('original', 'successor')
    return FIRST_CAPTURE if origin == 'original' else HERE


def source(p, lexical=False):
    for name, h in PINS.items():
        assert sha(child(PARENT, name)) == h
    old.checked(PINS['freeze.json'])
    margin, audit = [load(PARENT/f'results/{phase}.json') for phase in ('study', 'audit')]
    assert margin['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == PINS['results/study.json']
    closed, _ = old.parents()
    manifest, blocks, ledger = old.sources(lexical=lexical)
    assert pack(manifest) == closed['source_manifest'] == margin['source_manifest']
    assert ledger == closed['slot_ledger'] == margin['slot_ledger']
    assert sum(r['rows'] for r in manifest) == p['source_rows'] and len(blocks) == p['observed_blocks']
    assert len(ledger) == p['planned_slots'] and sum(x['status']=='NOT_OBSERVED' for x in ledger) == 6
    specs = {x['case_id']: x for x in closed['cases']}
    prior = {('0', k): {'minimum_mm': v['minimum_adjustment_mm'], 'primal': v['primal_vector'], 'layout': v['layout']}
             for k, v in specs.items()}
    prior.update({(x['margin'], x['case_id']): x for x in margin['roles']})
    assert all((m, c) in prior for m in p['margins'] for c in (POOLED, SHARED))
    return specs, prior, manifest, ledger, blocks


def header(pin, p, manifest, ledger):
    return {'status': 'PASS', 'version': VERSION, 'freeze_sha256': pin, 'parent_pins': PINS,
            'source_manifest': manifest, 'slot_ledger': ledger, 'units': p['units'], 'limits': p['limits'],
            'physical_validation': False, 'operating_authority': 'none', 'new_measurements': 0}


def gap_pairs(layout):
    records = sorted({g['scope'] for g in layout['groups']})
    assert len(records) == 2
    a, b = [{g['gamma']: g['variable'] for g in layout['groups'] if g['scope'] == k} for k in records]
    assert a.keys() == b.keys() and len(a) == 8
    return [(g, a[g], b[g]) for g in sorted(a, key=Q)]


def shared_start(layout, endpoint):
    shared = {g['gamma']: endpoint['primal'][g['variable']] for g in endpoint['layout']['groups']}
    values = {'D': Q(0), 'E': Q(endpoint['minimum_mm'])}
    values.update({b['variable']: Q(endpoint['primal'][b['variable']]) for b in layout['blocks']})
    values.update({g['variable']: Q(shared[g['gamma']]) for g in layout['groups']})
    return values


def result_digest(obj):
    return sha256(encoded(obj)).hexdigest()
