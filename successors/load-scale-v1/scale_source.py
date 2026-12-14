"""Bind the accepted transfer study and reopen its specimen observations."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
TRANSFER = HERE.parent/'load-transfer-v1'
sys.path.insert(0,str(TRANSFER))
import source as inherited
from transfer import restrict, shape_rows, trim
from verify_transfer import check_profile, derived_dual, rates_in, shape_ok
sys.path.remove(str(TRANSFER))


def need(ok, label):
    if not ok:
        raise ValueError(label)


def reopen(protocol, lexical=False):
    record = inherited.parent()
    for name,pin in protocol['source_files_sha256'].items():
        need(record.sha(record.child(OWNER,name))==pin,f'pinned source {name}')
    pin = protocol['source_files_sha256']['successors/load-transfer-v1/freeze.json']
    p = inherited.checked(pin)
    accepted,audit = (record.load(TRANSFER/'results'/f'{k}.json') for k in ('study','audit'))
    need(accepted['status']==audit['status']=='PASS' and accepted['freeze_sha256']==audit['freeze_sha256']==pin
         and accepted['counts']==audit['counts'],'accepted transfer analysis')
    names,single,manifest,ledger,blocks,spec = inherited.inputs(p,lexical=lexical)
    need(record.pack(manifest)==accepted['source_manifest'] and ledger==accepted['slot_ledger']
         and len(accepted['cases'])==p['expected_cases']==protocol['source_decisions'],'same observations and roles')
    need(len(blocks)==p['cohort']['observed_blocks'] and
         sum(len(b['points']) for b in blocks)==p['cohort']['source_rows'],'complete literal records')
    groups = {b['gamma'] for b in blocks}
    for name in names:
        seen = {b['gamma'] for b in blocks if b['record']==name and b['points'][0][1]<b['points'][-1][1]}
        need(seen==groups,'positive-span observations of every training rate')
    schedule = [(margin,family,train,names[1-i]) for margin in p['margins'] for family in p['shapes']
                for i,train in enumerate(names)]
    for row,(m,f,a,b) in zip(accepted['cases'],schedule,strict=True):
        need((row['margin'],row['shape'],row['train'],row['test'])==(m,f,a,b),'whole-specimen comparison')
    return accepted,single,manifest,ledger,blocks,spec
