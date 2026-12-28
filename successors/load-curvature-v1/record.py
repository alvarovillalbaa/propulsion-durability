"""Admit the frozen delamination sources and existing monotone optima."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'ae05/load-curvature/1.0.0'
FRONTIER = HERE.parent/'rate-sharing-v1.0.2'
PRIOR_KERNEL = HERE.parent/'rate-sharing-v1'
PINS = {'freeze.json':'535d2e2a4550cff21e2f926ad8ef461c59ded076e2fa092f83fc78ead5b47467',
        'results/study.json':'8dcb9cdf04c3b7651d36daf25b0bd5b8a51ac222aa0a546732bcb0bcc6f3d8f0',
        'results/audit.json':'6a65f97bd935586a2558fe6f020b9dfa3e157b8ac17fde97c64b5a74651c83da',
        'results/full-study.json.gz':'c1877a30f4697ab562d8b2f27061650e93b724ee14f6030693af0370d922ee0d'}


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


parent = module('_load_curvature_rate_interface',HERE.parent/'rate-sharing-v1.0.1'/'record.py')
margin = parent.old
load, sha, write, encoded, pack, child = (parent.load,parent.sha,parent.write,parent.encoded,parent.pack,parent.child)
need = margin.need
digest = parent.result_digest
POOLED, SHARED = parent.POOLED,parent.SHARED


def checked(pin):
    path = HERE/'freeze.json'
    need(sha(path) == pin,'frozen external identity')
    manifest = load(path)
    need(manifest['version'] == VERSION and manifest['before_first_complete_matrix'] is True,'frozen protocol')
    for base,files in [(HERE,manifest['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in files.items():
            need(sha(child(base,n)) == h,'bound file '+n)
    p = load(HERE/'protocol.json')
    need(p['version'] == VERSION and p['shapes'] == ['convex','concave','affine'],'registered shape domain')
    return p


def source(p, lexical=False):
    for name,h in PINS.items():
        need(sha(child(FRONTIER,name)) == h,'inherited frontier '+name)
    study,audit = [load(FRONTIER/f'results/{role}.json') for role in ('study','audit')]
    need(study['status'] == audit['status'] == 'PASS' and study['counts'] == audit['counts'] and
         study['freeze_sha256'] == audit['freeze_sha256'] == PINS['freeze.json'] and
         audit['study_sha256'] == PINS['results/study.json'] and audit['complete_nonnegative_gap_domain_checked'],
         'accepted prior frontier')
    specs,previous,manifest,ledger,blocks = parent.source(p,lexical=lexical)
    need(pack(manifest) == study['source_manifest'] and ledger == study['slot_ledger'],'same full source and censoring')
    need(len(specs) == 4 and len(previous) == 20 and sum(r['numeric_cells'] for r in manifest) == p['source_numeric_slots'],
         'full four scopes and five margins')
    return specs,previous,manifest,ledger,blocks


def header(pin,p,manifest,ledger):
    return {'status':'PASS','version':VERSION,'freeze_sha256':pin,'prior_frontier_pins':PINS,
            'margin_parent_pins':parent.PINS,'source_manifest':manifest,'slot_ledger':ledger,
            'units':p['units'],'limits':p['limits'],'physical_validation':False,
            'new_measurements':0,'operating_authority':'none'}
