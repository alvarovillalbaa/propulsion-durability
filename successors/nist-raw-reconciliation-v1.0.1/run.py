"""Explicit source-typing successor;unchanged separate reconciliation kernels."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent; PARENT = HERE.parent/'nist-raw-reconciliation-v1'; OWNER = HERE.parents[1]
sys.path.insert(0, str(PARENT)); import record
VERSION = 'ae05/nist-raw-reconciliation/1.0.1'

def need(value, reason):
    if not value: raise ValueError(reason)

def checked(pin):
    need(record.sha(HERE/'freeze.json') == pin, 'external corrected source freeze')
    for base, files in ((HERE, record.load(HERE/'freeze.json')['files_sha256']), (OWNER, record.load(HERE/'source-binding.json')['owner_files'])):
        for n, h in files.items():
            p = base/n
            need(not Path(n).is_absolute() and '..' not in Path(n).parts and not p.is_symlink() and p.resolve().is_relative_to(base) and record.sha(p) == h, 'corrected source drift/path:'+n)
    p = record.load(HERE/'protocol.json'); record.checked(p['parent_freeze_sha256'])
    need(record.sha(PARENT/'results/acquisition.json') == p['parent_acquisition_sha256'], 'original acquisition pin'); return p

def type_data(raw, row, spec):
    need(row['curl_returncode'] == 0 and row['HTTP_status_chain'][-1] == 200 and row['effective_url'] in spec['allowed_effective_urls'], 'complete official source response')
    need(row['headers'].get('content-type') is None, 'only absent source MIME is supported by this correction')
    need(0 < len(raw) <= 65536 and len(raw) == row['body']['bytes'], 'retained raw byte cap/length')
    import reconcile
    values, _, _ = reconcile.raw_data(raw); need(len(values) == 101, 'explicit ASCII101-entry contract')
    return 'ASCII_NIST101_contract;not_a_declared_HTTP_MIME'

def admit(pin):
    p = checked(pin); old = record.load(PARENT/'results/acquisition.json'); specs = record.load(PARENT/'requests.json')['sources']
    need(old['status'] == 'INCOMPLETE' and len(old['rows']) == 2, 'retained first incomplete acquisition')
    rows = []
    for row, spec in zip(old['rows'], specs, strict=True):
        need(row['id'] == spec['id'] and row['url'] == spec['url'], 'unchanged source selection')
        path = PARENT/row['body']['path']; need(record.sha(path) == row['body']['sha256'], 'inherited raw body hash')
        new = deepcopy(row); new['inherited_source_status'] = row['status']; new['body']['owner_path'] = str(path.relative_to(OWNER))
        if row['id'] == 'data':
            need(row['status'] == 'RETAINED_SOURCE_FAILURE', 'first MIMErefusal retained')
            new['explicit_type_view'] = type_data(path.read_bytes(), row, spec); new['source_MIME_declared'] = False
        else: need(row['status'] == 'ACQUIRED', 'unchanged acquired background')
        new['status'] = 'ACQUIRED_IN_EXPLICIT_VIEW'; rows.append(new)
    record.write(HERE/'results/acquisition.json', {'version': VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_acquisition_sha256': p['parent_acquisition_sha256'],
        'rows': rows, 'logical_source_GETs_cumulative': 2, 'HTTP_GET_attempts_cumulative': old['HTTP_GET_attempts_including_redirects'], 'additional_GETs': 0,
        'source_body_copies': 0, 'raw_bytes': old['raw_bytes'], 'automatic_retries': 0, 'original_incomplete_acquisition_preserved': True})
    print({'status': 'PASS', 'acquisition_sha256': record.sha(HERE/'results/acquisition.json')})

def sources(pin, acquisition_sha):
    checked(pin); need(record.sha(HERE/'results/acquisition.json') == acquisition_sha, 'corrected acquisition hash'); view = record.load(HERE/'results/acquisition.json')
    need(view['status'] == 'PASS' and view['additional_GETs'] == 0 and view['source_body_copies'] == 0 and len(view['rows']) == 2, 'complete explicit source view')
    old = record.load(PARENT/'results/acquisition.json'); specs = record.load(PARENT/'requests.json')['sources']; bodies = {}
    for row, original, spec in zip(view['rows'], old['rows'], specs, strict=True):
        path = OWNER/row['body']['owner_path']; expected = PARENT/original['body']['path']
        need(path == expected and path.parent == PARENT/'raw' and not path.is_symlink() and record.sha(path) == row['body']['sha256'] == original['body']['sha256'], 'unchanged inherited source bytes')
        need(row['id'] == original['id'] == spec['id'] and row['url'] == original['url'] == spec['url'] and row['effective_url'] in spec['allowed_effective_urls'], 'exact official source binding')
        if row['id'] == 'data': need(row['source_MIME_declared'] is False and row['headers'].get('content-type') is None and row['explicit_type_view'] == 'ASCII_NIST101_contract;not_a_declared_HTTP_MIME', 'explicit missing-MIME meaning')
        bodies[row['id']] = path.read_bytes()
    return bodies

def header(pin, acquisition_sha):
    old = OWNER/'successors/nist-fatigue-tail-v1'
    return {'version': VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha,
        'parent_acquisition_sha256': record.sha(PARENT/'results/acquisition.json'), 'prior_study_sha256': record.sha(old/'results/study.json'),
        'prior_audit_sha256': record.sha(old/'results/independent.json'), 'prior_source_card_sha256': record.sha(old/'source-card.json'),
        'prior_models_or_outcomes_changed': False, 'raw_HTTP_bodies_retained': True, 'new_source_observations': 0, 'new_physical_tests': 0,
        'new_untouched_holdout': False, 'physical_unit_identity_recovered': False, 'censoring_or_rounding_mechanism_verified': False,
        'IID_sampling_verified': False, 'qualified_material_or_component_life': False, 'operating_authority': 'none'}

def capture(pin, acquisition_sha):
    bodies = sources(pin, acquisition_sha); old = OWNER/'successors/nist-fatigue-tail-v1'; prior = record.load(old/'results/study.json')
    import reconcile
    return {**header(pin, acquisition_sha), 'reconciliation': reconcile.reconcile(bodies['data'], bodies['background'], (old/'sources/nist-background-table.txt').read_bytes(), prior['source_records'])}

def verify(report, pin, acquisition_sha, study_sha):
    bodies = sources(pin, acquisition_sha); expected = header(pin, acquisition_sha)
    need(set(report) == set(expected)|{'reconciliation'}, 'complete corrected report fields')
    for k, v in expected.items(): need(type(report[k]) is type(v) and report[k] == v, 'corrected source metadata:'+k)
    old = OWNER/'successors/nist-fatigue-tail-v1'; prior = record.load(old/'results/study.json'); import audit as independent
    value = independent.reconcile(bodies['data'], bodies['background'], (old/'sources/nist-background-table.txt').read_bytes(), prior['source_records'])
    need(value == report['reconciliation'], 'every corrected source/header/value/occurrence relation')
    need('reconcile' not in sys.modules, 'primary parser imported by corrected audit')
    return {'version': VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha, 'study_sha256': study_sha,
        'counts': {'raw_values': 101, 'background_values': 101, 'old_transcription_values': 101, 'old_study_unit_conversions': 101, 'locator_links': 101,
            'value_groups': len(value['value_groups']), 'candidate_locator_edges': value['candidate_locator_edges']},
        'primary_parser_imported': False, 'shared_driver_metadata_and_source_view': True, 'separate_grammar_HTML_and_relational_join': True,
        'new_statistical_fit': False, 'new_physical_evidence': False, 'network_calls': 0, 'operating_authority': 'none'}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('admit', 'capture', 'audit', 'replay', 'audit-replay')); p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--acquisition-sha256'); p.add_argument('--study-sha256'); p.add_argument('--audit-sha256'); a = p.parse_args()
    if a.mode == 'admit': admit(a.freeze_sha256)
    else:
        auditing = a.mode in ('audit', 'audit-replay'); replay = a.mode in ('replay', 'audit-replay'); path = HERE/'results'/('audit.json' if auditing else 'study.json')
        if not replay: need(not path.exists(), 'preserve first corrected result')
        else: need(record.sha(path) == (a.audit_sha256 if auditing else a.study_sha256), 'external corrected replay pin')
        if auditing:
            need(record.sha(HERE/'results/study.json') == a.study_sha256, 'external corrected study pin')
            result = verify(record.load(HERE/'results/study.json'), a.freeze_sha256, a.acquisition_sha256, a.study_sha256)
        else: result = capture(a.freeze_sha256, a.acquisition_sha256)
        if replay: need(record.encoded(result) == path.read_bytes(), 'byte-exact corrected replay')
        else: record.write(path, result)
        print({'status': 'PASS', 'mode': a.mode, 'sha256': record.sha(path)})
