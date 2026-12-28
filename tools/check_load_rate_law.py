"""Whole-report scientific refusals and conditional rate-law FND envelopes."""
import argparse
import copy
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/load-rate-law-v1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
import audit
import record
from analyze_load_rate_law import FREEZE, STUDY, AUDIT


def negative(check=False):
    p = record.checked(FREEZE)
    assert record.sha(STAGE / 'results/study.json') == STUDY and record.sha(STAGE / 'results/audit.json') == AUDIT
    d = record.load(STAGE / 'results/study.json')
    good = record.load(STAGE / 'results/audit.json')
    assert good['status'] == 'PASS' and good['study_sha256'] == STUDY and good['counts'] == d['counts']
    def positive(x):
        return next(c for c in x['cases'] if F(c['minimum_adjustment_mm']) > 0)
    def omit_hull(x):
        key = next(k for k, v in x['block_hulls'].items() if len(v) > 2)
        vertices = x['block_hulls'][key]
        x['block_hulls'][key] = [min(vertices), max(vertices)]
    mutations = [
        ('missing-case', lambda x: x['cases'].pop()),
        ('physical-law-promotion', lambda x: x['limits'].update(physical_material_law_identified=True)),
        ('source-digest-forgery', lambda x: x['source_manifest'][0].update(numeric_sha256='0' * 64)),
        ('absent-block-promoted', lambda x: next(v for v in x['slot_ledger'] if v['status'] == 'NOT_OBSERVED').update(status='OBSERVED')),
        ('missing-hull-vertex', omit_hull),
        ('false-global-minimum', lambda x: positive(x).update(minimum_adjustment_mm='0')),
        ('invalid-dual-source-pair', lambda x: positive(x)['critical_lower_bound']['upper_source'].update(last_row=10**9)),
        ('false-sharp-rate-upper', lambda x: x['cases'][0]['rate_marginals'][0].update(maximum_rate_mm_cycle='1')),
        ('missing-rate-group', lambda x: x['cases'][0]['groups'].pop()),
        ('missing-load-order', lambda x: next(c for c in x['cases'] if c['ordering'] == 'gamma')['order'].pop()),
        ('false-full-witness-intercept', lambda x: x['cases'][0]['witnesses'][0]['blocks'][0].update(intercept_mm='1000000')),
        ('false-budget-compatibility', lambda x: x['cases'][0]['screens'][0].update(compatible=not x['cases'][0]['screens'][0]['compatible'])),
        ('wrong-version', lambda x: x.update(version='unversioned')),
        ('calibrated-rate-interval-promotion', lambda x: x['limits'].update(calibrated_rate_uncertainty=True))]
    checks = []
    for label, mutate in mutations:
        fake = copy.deepcopy(d)
        mutate(fake)
        try:
            audit.verify(fake, p)
        except (AssertionError, ValueError, KeyError, IndexError, TypeError) as e:
            checks.append({'case': label, 'rejected': True, 'structured_errors': [{'code': 'Load_rate_law_certificate_refused', 'message': str(e)}]})
        else:
            raise AssertionError('forgery admitted: ' + label)
    result = {'status': 'PASS', 'complete_report_refusals': len(checks), 'pinned_complete_independent_audit': True,
        'checks': checks, 'checker_sha256': record.sha(Path(__file__)), 'study_sha256': STUDY, 'audit_sha256': AUDIT}
    path = OUT / 'load-rate-law-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print({'status': 'PASS', 'complete_report_refusals': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(FREEZE)
    path = OUT / 'load-rate-law-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    units = {'coordinate': 'mm', 'cycles': 'cycle', 'rate': 'mm/cycle', 'nominal_gamma': '1'}
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER) + verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found.append({'code': 'Load_rate_law_units_refused', 'path': 'units'})
        return found
    prefix = 'successors/load-rate-law-v1/'
    payloads = [('freeze', prefix + 'freeze.json'), ('source-binding', prefix + 'source-binding.json'),
        ('study', prefix + 'results/study.json'), ('audit', prefix + 'results/audit.json'),
        ('analysis', 'docs/results/2026/11-20/load-rate-law-analysis.json')]
    artifacts, checks = [], []
    for label, payload in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:load-rate-law:1.0.0:' + label, 'project_id': 'AE-05',
            'artifact_type': 'ConditionalNominalLoadRateLawCertificate', 'producer_version': 'sha256:' + FREEZE,
            'payload_schema': 'ae05/load-rate-law/' + label + '/1.0.0', 'payload_path': payload,
            'payload_sha256': record.sha(OWNER / payload), 'units': dict(units), 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:' + FREEZE,
                'source_refs': ['urn:sha256:' + FREEZE], 'parent_artifact_ids': []},
            'limitations': ['All 16777 exposed source rows and earlier methods are reused. No new measurement, independent holdout, paper-body review, physical serial, image/load/clock calibration or authenticated actual transient load.',
                'Constant nonnegative rates and their nominal-gamma sharing/order are declared model families. Independent block intercepts relax continuity. Fits are retrospective and do not identify physical load-history effects, a material law, author-model reproduction, fatigue damage or life.',
                'Exact primal/dual geometry closes continuous global minimum allowances and sharp rate marginals at that allowance. These are not calibrated uncertainty intervals, an independent parameter box or between-sample error bounds.',
                'All 52 planned slots and six absent blocks remain. No missing outcome or specimen-failure label is invented. Primary hull/envelope discovery and independent source/facet/primal/dual auditing share Fraction and IO, not optimizer code; no formal proof checker.',
                'No source, frozen protocol or first outcome overwritten. No native predictor admission, operation, hardware, publication, new installation, source export or recovered-laptop merge. FND verifies structure and bytes, not physical truth.']}
        assert not errors(obj), errors(obj)
        target = OUT / ('load-rate-law-' + label + '.artifact.json')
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
                fake['units']['rate'] = 'm/cycle'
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
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    globals()[a.mode](a.check)
