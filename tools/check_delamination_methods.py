"""Actual complete-report refusals and portable derived artifact envelopes."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/delamination-methods-v1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
import audit
import record
from analyze_delamination_methods import FREEZE, STUDY, AUDIT


def negative(check=False):
    record.checked(FREEZE)
    d = record.load(STAGE / 'results/study.json')
    assert record.sha(STAGE / 'results/study.json') == STUDY
    positive = audit.verify(d)
    assert positive['status'] == 'PASS'
    mutations = [
        ('missing-record', lambda x: x['records'].pop()),
        ('resolution-promoted-to-error', lambda x: x.update(resolution_is_error_bound=True)),
        ('fixture-stop-promoted-to-specimen-failure', lambda x: x.update(specimen_failure_labels_created=1)),
        ('moment-ratio-used-as-energy-ratio', lambda x: x.update(energy_ratio_exact='1/5')),
        ('physical-validation-promotion', lambda x: x.update(physical_validation=True)),
        ('source-cells-changed', lambda x: x['records'][0].update(numeric_sha256='0' * 64)),
        ('clock-conflict-erased', lambda x: x['records'][0].update(integer_cycle_offset_interval=[0, 0])),
        ('missing-planned-slot', lambda x: x['records'][1]['slots'].pop()),
        ('nominal-load-forgery', lambda x: x['records'][0]['slots'][0].update(Mmin_Nm='8.27')),
        ('outside-cycle-erased', lambda x: x['records'][0]['slots'][0].update(zero_offset_outside_rows=999)),
        ('order-floor-erased', lambda x: x['records'][0]['scopes'][0].update(minimum_allowance_mm='0')),
        ('carried-path-forgery', lambda x: x['records'][0]['scopes'][0]['path_mm'].__setitem__(0, '999'))]
    checks = []
    for label, mutate in mutations:
        fake = copy.deepcopy(d)
        mutate(fake)
        try:
            audit.verify(fake)
        except (AssertionError, ValueError, KeyError, IndexError, TypeError) as e:
            checks.append({'case': label, 'rejected': True, 'structured_errors': [{'code': 'Method_reconciliation_refused', 'message': str(e)}]})
        else:
            raise AssertionError('forgery admitted: ' + label)
    result = {'status': 'PASS', 'complete_report_refusals': len(checks), 'positive_complete_independent_audit': True,
        'checks': checks, 'checker_sha256': record.sha(Path(__file__)), 'study_sha256': STUDY, 'audit_sha256': AUDIT}
    path = OUT / 'delamination-methods-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print({'status': 'PASS', 'complete_report_refusals': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(FREEZE)
    path = OUT / 'delamination-methods-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    units = {'cycle': 'cycle', 'coordinate': 'mm', 'moment': 'N*m', 'energy_release_rate': 'J/m^2', 'moment_ratio': '1', 'energy_ratio': '1'}
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER) + verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found.append({'code': 'Method_units_refused', 'path': 'units'})
        return found
    artifacts, checks = [], []
    for label, payload in [('methods', 'successors/delamination-methods-v1/methods.json'),
            ('study', 'successors/delamination-methods-v1/results/study.json'),
            ('audit', 'successors/delamination-methods-v1/results/audit.json')]:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:delamination-methods:1.0.0:' + label,
            'project_id': 'AE-05', 'artifact_type': 'PublishedMethodsReconciliation', 'producer_version': 'sha256:' + FREEZE,
            'payload_schema': 'ae05/delamination-methods/' + label + '/1.0.0', 'payload_path': payload,
            'payload_sha256': record.sha(OWNER / payload), 'units': dict(units), 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:' + FREEZE,
                'source_refs': ['urn:sha256:' + FREEZE, 'https://doi.org/10.1016/j.ijfatigue.2023.107595'], 'parent_artifact_ids': []},
            'limitations': ['One assessor read selected public preprint sections;two typed schedules are not independent human review. No authenticated local article body,publisher-version comparison or raw-image audit.',
                'Nominal printed geometry,Gc,loads,cadence and fixture-wire termination reports do not authenticate individual observations,physical serial,absolute origin,clock or stop cycle.',
                'Resolution is not an error distribution or hard bound. Authored order-consistency screens are retrospective mathematical requirements,not source smoothing,physical error attribution,fatigue-law calibration or material life.',
                'Retain all missing planned slots and incompatible nominal-clock constraints. No specimen-failure label,native predictor admission,new measurement,operating authority,hardware or recovered-laptop merge. FND validates structure and bytes,not authenticity or scientific truth.']}
        assert not errors(obj), errors(obj)
        target = OUT / ('delamination-methods-' + label + '.artifact.json')
        if check:
            assert target.read_bytes() == record.encoded(obj)
        else:
            record.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': record.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0' * 64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['coordinate'] = 'm'
            found = errors(fake)
            assert found
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'structured_tamper_refusals': len(checks),
        'checks': checks, 'FND_source_changed': False, 'physical_validation': False, 'new_measurements': 0}
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print({'status': 'PASS', 'artifacts': len(artifacts), 'structured_tamper_refusals': len(checks)})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['negative', 'contracts'])
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    globals()[a.mode](a.check)
