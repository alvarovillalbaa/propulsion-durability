"""Bind the accepted multiplicative reference and its measured input."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'load-scale-v1'
sys.path.insert(0,str(PARENT))
from scale_source import check_profile, derived_dual, inherited, need, rates_in, reopen, shape_ok, shape_rows, trim
from scale_fit import OBJECTIVE, SCALE, scaled_face
sys.path.pop(0)

Q_LOW = 'target_base_rate'
ROLE_KEYS = ('case_id','margin','shape','train','test')


def inputs(p,*,lexical=False):
    record = inherited.parent()
    pins = p['source_files_sha256']
    for name,digest in pins.items():
        need(record.sha(record.child(OWNER,name))==digest,f'bound multiplicative result {name}')
    protocol,freeze = [record.load(PARENT/f'{name}.json') for name in ('protocol','freeze')]
    study,audit = [record.load(PARENT/'results'/f'{name}.json') for name in ('study','audit')]
    receipt = record.load(OWNER/'docs/results/2026/11-25/load-scale-verification.json')
    pin = pins['successors/load-scale-v1/freeze.json']
    need(study['status']==audit['status']==receipt['status']=='PASS' and
         study['counts']==audit['counts']==receipt['counts'] and
         study['freeze_sha256']==audit['freeze_sha256']==receipt['freeze_sha256']==pin and
         protocol['version']==freeze['version'] and freeze['before_first_complete_matrix'] and
         protocol['source_files_sha256']==freeze['source_files_sha256'],'same accepted parent science')
    for name in ('study','audit'):
        need(receipt['scientific_sha256'][name]==pins[f'successors/load-scale-v1/results/{name}.json'],
             'canonical parent result')
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(record.child(PARENT,name))==digest,f'accepted source method {name}')
    transfer,single,manifest,ledger,blocks,spec = reopen(protocol,lexical=lexical)
    need(record.pack(manifest)==study['source_manifest'] and ledger==study['slot_ledger'] and
         len(study['cases'])==len(transfer['cases'])==p['source_decisions'],'same measurements and rate roles')
    for scale,prior in zip(study['cases'],transfer['cases'],strict=True):
        need(all(scale[k]==prior[k] for k in ROLE_KEYS) and
             scale['training_optimum_mm']==prior['training_optimum_mm'] and
             scale['test_own_optimum_mm']==prior['test_own_optimum_mm'],'same accepted errors and comparisons')
    return study,single,manifest,ledger,blocks,spec,transfer['shared_layout']
