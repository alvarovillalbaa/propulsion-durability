"""Complete-report refusals and portable conditional timing artifacts."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/block-timing-v1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
import audit
import record
from analyze_block_timing import FREEZE, STUDY, AUDIT


def negative(check=False):
    record.checked(FREEZE)
    d = record.load(STAGE / 'results/study.json')
    assert record.sha(STAGE / 'results/study.json') == STUDY
    assert audit.verify(d)['status'] == 'PASS'
    mutations = [
        ('missing-record', lambda x: x['records'].pop()),
        ('physical-delay-promotion', lambda x: x['limits'].update(physical_delays_identified=True)),
        ('invented-full-endpoints', lambda x: x['records'][0].update(physical_full_start_end_cycles=[0, 110150])),
        ('too-small-duration-budget', lambda x: x['records'][0].update(minimum_internal_duration_deviation_cycles=10)),
        ('switch-box-forgery', lambda x: x['records'][0]['switch_boxes'][0].update(lower_N=0)),
        ('marginal-forgery', lambda x: x['records'][0]['sharp_boundary_marginals'][0].update(lower_N=0)),
        ('outer-partial-promoted-to-full', lambda x: x['records'][0]['sharp_observed_window_occupancy'][0].update(partial_observed_window=False)),
        ('absent-block-attained', lambda x: x['records'][1]['plan_slots'][-1].update(status='OBSERVED_INTERNAL')),
        ('free-optimum-forgery', lambda x: x['records'][0]['free_label_box_extrema'][0].update(weighted_gamma_cycles='0')),
        ('missing-bellman-state', lambda x: x['records'][0]['minimum_budget_functional']['layers'][0].pop()),
        ('bellman-cost-forgery', lambda x: x['records'][0]['minimum_budget_functional']['layers'][0][0].__setitem__(1, 999)),
        ('truncated-attaining-path', lambda x: x['records'][0]['attaining_boundaries'].pop()),
        ('specimen-failure-label', lambda x: x['records'][0].update(specimen_failure_created=True)),
        ('conditioned-optimum-forgery', lambda x: x['records'][0]['minimum_budget_functional']['extrema'][0].update(weighted_gamma_cycles='0'))]
    checks = []
    for label, mutate in mutations:
        fake = copy.deepcopy(d)
        mutate(fake)
        try:
            audit.verify(fake)
        except (AssertionError, ValueError, KeyError, IndexError, TypeError) as e:
            checks.append({'case': label, 'rejected': True, 'structured_errors': [{'code': 'Conditional_timing_refused', 'message': str(e)}]})
        else:
            raise AssertionError('forgery admitted: ' + label)
    result = {'status': 'PASS', 'complete_report_refusals': len(checks), 'positive_complete_independent_audit': True,
        'checks': checks, 'checker_sha256': record.sha(Path(__file__)), 'study_sha256': STUDY, 'audit_sha256': AUDIT}
    path = OUT / 'block-timing-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print({'status': 'PASS', 'complete_report_refusals': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(FREEZE)
    path = OUT / 'block-timing-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    units = {'cycle': 'cycle', 'duration_departure': 'cycle', 'gamma': '1', 'weighted_gamma': 'cycle'}
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER) + verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found.append({'code': 'Conditional_timing_units_refused', 'path': 'units'})
        return found
    artifacts, checks = [], []
    prefix = 'successors/block-timing-v1/'
    for label, payload in [('freeze', prefix + 'freeze.json'), ('source-binding', prefix + 'source-binding.json'),
            ('study', prefix + 'results/study.json'), ('audit', prefix + 'results/audit.json'),
            ('analysis', 'docs/results/2026/11-20/block-timing-analysis.json')]:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:block-timing:1.0.0:' + label,
            'project_id': 'AE-05', 'artifact_type': 'ConditionalBlockTimingAndNominalLoad', 'producer_version': 'sha256:' + FREEZE,
            'payload_schema': 'ae05/block-timing/' + label + '/1.0.0', 'payload_path': payload,
            'payload_sha256': record.sha(OWNER / payload), 'units': dict(units), 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:' + FREEZE,
                'source_refs': ['urn:sha256:' + FREEZE], 'parent_artifact_ids': []},
            'limitations': ['Same two exposed source records/all16777rows and earlier one-assessor selected-preprint methods;no new observations,local article body or independent physical review.',
                'Integer switch convention and uniform internal duration-departure family are authored. Exact minima,witnesses and sharp occupancy bounds do not identify physical delays,clock error,actual load or a correction to source cycles.',
                'First/last occupancy is clipped to the recorded window;complete physical start/end times,six absent blocks and fixture-stop cycle stay unknown. No specimen-failure or RUL label.',
                'Constant rounded gamma targets define a nominal cycle functional,not measured energy,physical crack-driving work,damage,material law or life. Controller transients and calibration remain open.',
                'Whole future-containing histories and complete finite graph checks support the stated conditional model only. No causal/native admission,operating authority,hardware,publication,installation or recovered-laptop merge. FND checks structure/bytes,not scientific truth.']}
        assert not errors(obj), errors(obj)
        target = OUT / ('block-timing-' + label + '.artifact.json')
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
                fake['units']['weighted_gamma'] = 'J'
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
