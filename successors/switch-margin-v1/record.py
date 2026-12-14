"""Immutable closed- and open-gap source admission."""
from contextlib import contextmanager
from fractions import Fraction as Q
from pathlib import Path
import importlib.util
import sys

HERE=Path(__file__).resolve().parent
OWNER=HERE.parents[1]
OPEN=HERE.parent/'open-gap-v1'
VERSION='ae05/switch-margin/1.0.0'
OPEN_PINS={'freeze.json':'3bd87a64f3c5eb3f7756887440060cac8cae1444d882da4893c135dbff8eb902',
    'results/study.json':'d289eaa7461200b415f0a4a167a6dc84c4b0c998d7e0e99463cf19b8bd6cd4aa',
    'results/audit.json':'70cf8516ec419e42c5c16664d419d829bdd654e4a69f3953da456b3e12eadb18'}
spec=importlib.util.spec_from_file_location('_switch_open_records',OPEN/'record.py')
open_record=importlib.util.module_from_spec(spec)
spec.loader.exec_module(open_record)
sha, load, encoded, pack, write=open_record.sha,open_record.load,open_record.encoded,open_record.pack,open_record.write
PINS={'open-gap-v1':OPEN_PINS, 'continuous-growth-v1':open_record.PINS}


def need(condition,message):
    if not condition:
        raise ValueError(message)


def child(base,name):
    p=base/name
    need(not Path(name).is_absolute() and '..' not in Path(name).parts and not p.is_symlink() and p.resolve().is_relative_to(base),'confined evidence path')
    return p


def checked(pin):
    freeze=HERE/'freeze.json'
    need(sha(freeze)==pin,'external freeze identity')
    data=load(freeze)
    need(data['version']==VERSION and data['before_first_complete_matrix'] is True,'frozen version')
    for scope,files in [(HERE,data['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for name,h in files.items():
            need(sha(child(scope,name))==h,'bound file differs: '+name)
    p=load(HERE/'protocol.json')
    need(p['version']==VERSION,'protocol version')
    return p


def parents():
    closed=open_record.parent()
    for n,h in OPEN_PINS.items():
        need(sha(OPEN/n)==h,'open-gap parent identity')
    opened=load(OPEN/'results/study.json')
    audit=load(OPEN/'results/audit.json')
    need(opened['status']==audit['status']=='PASS' and audit['study_sha256']==OPEN_PINS['results/study.json'],'accepted open-gap parent')
    need(opened['counts']==audit['counts'] and len(opened['cases'])==len(closed['cases'])==4,'complete aligned parents')
    need(all(a['case_id']==b['case_id'] and Q(a['minimum_adjustment_mm'])==Q(b['infimum_mm']) and b['attained'] is False
        for a,b in zip(closed['cases'],opened['cases'],strict=True)),'same scopes and infima')
    return closed,opened


def sources(lexical=False):
    return open_record.sources(lexical=lexical)


def ancestor(name):
    return open_record.ancestor(name)


@contextmanager
def open_alias():
    previous=sys.modules['record']
    sys.modules['record']=open_record
    try:
        yield
    finally:
        sys.modules['record']=previous


def open_audit():
    with open_alias():
        return open_record.module('_switch_open_certificate_audit',OPEN/'audit.py')


def header(pin,p,closed):
    return {'status':'PASS','version':VERSION,'freeze_sha256':pin,'parent_pins':PINS,
        'limits':p['limits'],'units':p['units'],'source_manifest':closed['source_manifest'], 'slot_ledger':closed['slot_ledger'],
        'margins':p['margins'],'whole_margin_continuum_bounded':True,'intermediate_optima_claimed_exact':False,
        'new_measurements':0,'physical_validation':False,'operating_authority':'none','native_or_consumer_admission':False,
        'floating_discovery_in_replay':False,'old_native_python311_refusal_retired':False}
