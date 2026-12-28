"""Verification harness1.0.1: structure a frozen auditor missing-row refusal without changing science."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
from unittest.mock import patch

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/continuous-growth-v1'
OUT = OWNER / 'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
import audit
import record
from analyze_continuous_growth import FREEZE, STUDY, AUDIT, UNITS


def refused(label, call):
    try:
        call()
    except (AssertionError, ValueError, KeyError, IndexError, TypeError, StopIteration) as e:
        return {'case': label, 'rejected': True, 'structured_errors': [{'code': 'Continuous_growth_certificate_refused', 'message': str(e)}]}
    raise AssertionError('forgery admitted: '+label)


def negative(check=False):
    p = record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json') == STUDY and record.sha(STAGE/'results/audit.json') == AUDIT
    d = record.load(STAGE/'results/study.json')
    checks = []
    for label, mutate in [
        ('wrong-status', lambda x: x.update(status='QUALIFIED')),
        ('wrong-version', lambda x: x.update(version='main')),
        ('physical-calibration-promotion', lambda x: x['limits'].update(physical_validation=True)),
        ('memory-mechanism-promotion', lambda x: x['limits'].update(physical_memory_mechanism_identified=True)),
        ('actual-switch-promotion', lambda x: x['limits'].update(actual_load_or_switch_times_verified=True)),
        ('integer-duration-promotion', lambda x: x['limits'].update(old_integer_duration_timing_constraints_imposed=True)),
        ('open-gap-attainment-promotion', lambda x: x['limits'].update(open_gap_attainment_proved=True)),
        ('floating-discovery-replay-promotion', lambda x: x.update(floating_discovery_replayed=True)),
        ('wrong-timing-class', lambda x: x.update(timing_class='measured clock')),
        ('source-hash-forgery', lambda x: x['source_manifest'][0].update(raw_sha256='0'*64)),
        ('missing-plan-slot', lambda x: x['slot_ledger'].pop()),
        ('missing-parent-case', lambda x: x['accepted_parent_case_ledger'].pop()),
        ('missing-new-case', lambda x: x['cases'].pop()),
        ('missing-block-layout', lambda x: x['cases'][0]['layout']['blocks'].pop())]:
        fake = copy.deepcopy(d)
        mutate(fake)
        checks.append(refused(label, lambda: audit.verify(fake, p)))
    primals = []
    for label, mutate in [
        ('false-zero-optimum', lambda x: x['cases'][0].update(minimum_adjustment_mm='0')),
        ('false-primal-allowance', lambda x: x['cases'][0]['primal_vector'].update(E='0')),
        ('forged-full-prediction-tape', lambda x: x['cases'][0]['witness'].update(prediction_stream_sha256='0'*64)),
        ('switch-outside-gap', lambda x: x['cases'][0]['witness']['bridges'][0].update(chosen_switch_N='0')),
        ('false-equal-rate-identity', lambda x: x['cases'][0]['witness']['bridges'][0].update(equal_rates_any_switch=not x['cases'][0]['witness']['bridges'][0]['equal_rates_any_switch'])),
        ('physical-event-witness-promotion', lambda x: x['cases'][0]['witness']['bridges'][0].update(physical_switch_identified=True))]:
        fake = copy.deepcopy(d)
        mutate(fake)
        primals.append(refused(label, lambda: audit.verify(fake, p)))
    duals = []
    for label, mutate in [
        ('negative-dual-weight', lambda x: x['cases'][0]['dual_support'][0].update(weight='-1')),
        ('missing-dual-lower', lambda x: x['cases'][0].update(dual_support=[])),
        ('non-source-constraint', lambda x: next(r for r in x['cases'][0]['dual_support'] if r['kind'].startswith('OBS_')).update(source_row=999999)),
        ('dual-coefficient-forgery', lambda x: x['cases'][0]['dual_support'][0]['coefficients'].update(unknown_variable='1'))]:
        fake = copy.deepcopy(d)
        mutate(fake)
        duals.append(refused(label, lambda: audit.verify(fake, p)))
    result = {'status': 'PASS', 'complete_report_refusals': len(checks), 'continuous_primal_refusals': len(primals), 'source_dual_refusals': len(duals),
        'checks': checks, 'primal_checks': primals, 'dual_checks': duals, 'checker_sha256': record.sha(Path(__file__)),
        'study_sha256': STUDY, 'audit_sha256': AUDIT, 'pinned_positive_complete_audit': True, 'verification_harness_version': '1.0.1', 'original_checker_sha256': '94016125dbfc3f104749403208066397b56642bc350d03515f4e543960713f5b'}
    path = OUT/'continuous-growth-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print({'status': 'PASS', 'report_refusals': len(checks), 'primal_refusals': len(primals), 'dual_refusals': len(duals)})


def graph(cat):
    d = record.load(STAGE/'results/study.json')
    assert record.sha(STAGE/'results/study.json') == STUDY
    assert cat['version'] == 'ae05/continuous-growth/lineage/1.0.0' and cat['study_sha256'] == STUDY and cat['unit_roles'] == UNITS
    assert cat['accepted_parent_reports'] == record.PINS
    expected_sources = [{'path': str((record.SOURCE/s['record']).relative_to(OWNER)), 'sha256': s['raw_sha256'], 'rows': s['rows']} for s in d['source_manifest']]
    expected_streams = [{'case_id': c['case_id'], 'source_point_checks': c['witness']['source_point_checks'], 'sha256': c['witness']['prediction_stream_sha256'],
        'tape_carried': False, 'all_reconstruction_inputs_carried_or_source_pinned': True} for c in d['cases']]
    proposals = []
    count = 0
    for c in d['cases']:
        binding = c['proposal_binding']
        if 'selection_path' not in binding:
            continue
        n = Path(binding['selection_path'])
        path = STAGE/n
        assert not n.is_absolute() and '..' not in n.parts and not path.is_symlink() and path.resolve().is_relative_to(STAGE/'results/proposals')
        assert record.sha(path) == binding['selection_sha256']
        selection = record.load(path)
        for attempt in selection['attempts']:
            n = Path(attempt['path'])
            target = STAGE/n
            assert not n.is_absolute() and '..' not in n.parts and not target.is_symlink() and target.resolve().is_relative_to(STAGE/'results/proposals')
            assert record.sha(target) == attempt['sha256']
            count += 1
        proposals.append({'case_id': c['case_id'], **binding, 'attempts': selection['attempts']})
    assert (cat['raw_source_files'], cat['prediction_streams'], cat['captured_proposals']) == (expected_sources, expected_streams, proposals)
    for n, h in record.PINS.items():
        assert record.sha(OWNER/n) == h
    for s in expected_sources:
        assert record.sha(OWNER/s['path']) == s['sha256']
    return {'raw_source_files_reopened': 2, 'accepted_parent_reports_reopened': 2, 'captured_selections_reopened': 3,
        'captured_basis_attempts_reopened': count, 'complete_prediction_stream_links': 4, 'source_predictions_regenerated_by_graph': False}


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(FREEZE)
    path = OUT / 'continuous-growth-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    catalogue = record.load(OUT / 'continuous-growth-lineage.json')
    reopened = graph(catalogue)
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != UNITS:
            found.append({'code': 'Continuous_growth_dimensionless_units_refused', 'path': 'units'})
        return found
    prefix = 'successors/continuous-growth-v1/'
    payloads = [('freeze', prefix+'freeze.json'), ('source-binding', prefix+'source-binding.json'),
        ('study', prefix+'results/study.json'), ('audit', prefix+'results/audit.json'),
        ('analysis', 'docs/results/2026/11-21/continuous-growth-analysis.json'),
        ('lineage', 'docs/results/2026/11-21/continuous-growth-lineage.json')]
    artifacts, checks = [], []
    for label, payload in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:continuous-growth:1.0.0:'+label, 'project_id': 'AE-05',
            'artifact_type': 'ConditionalContinuousGrowthCertificate', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'ae05/continuous-growth/'+label+'/1.0.0', 'payload_path': payload,
            'payload_sha256': record.sha(OWNER / payload), 'units': dict(UNITS), 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                'source_refs': ['urn:sha256:'+FREEZE], 'parent_artifact_ids': []},
            'limitations': [
                'Both exposed source files/all16777rows/100662numeric cells/52slots and57parent cases remain. Four complete reference cases reuse two repetitions;they are not independent specimens. No physical or prospective validation.',
                'Continuous ordered nominal-gamma rates use independent closed real source gaps. No earlier integer-duration coupling or open-gap attainment. Chosen switches are mathematical witnesses,not identified physical events.',
                'Floating discovery proposes captured bases only. Exact full-source primals and source/bridge/order duals prove the minima. Replay rebuilds certificates from saved bases;floating discovery is not rerun or claimed cross-runtime identical.',
                'Coordinate allowances are minimax geometry,not calibrated coordinate/clock error,physical material history,memory,fatigue law,life or causal forecasts. Signed coordinates and fixture-stop censoring stay unchanged.',
                'New auditor reuses the separate frozen lexical parser and reconstructs constraints without importing primary LP/hull/basis/matrix code. Source,Fraction,IO and written theory are shared;not a formal proof checker. Native strict3.11failure remains.',
                'No empirical source,measurement,installation,hardware,publication,operation,native admission or recovered-laptop merge. Fresh gitless export/install remain storage-gated. FNDvalidates bytes/structure,not physical truth.']}
        assert not errors(obj), errors(obj)
        target = OUT / ('continuous-growth-'+label+'.artifact.json')
        if check:
            assert target.read_bytes() == record.encoded(obj)
        else:
            record.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': record.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['uniform_allowance'] = 'V'
            found = errors(fake)
            assert found
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    graph_checks = []
    for kind in ['missing-source', 'forged-proposal-hash', 'missing-prediction-stream']:
        fake = copy.deepcopy(catalogue)
        if kind == 'missing-source':
            fake['raw_source_files'].pop()
        elif kind == 'forged-proposal-hash':
            fake['captured_proposals'][0]['selection_sha256'] = '0'*64
        else:
            fake['prediction_streams'].pop()
        graph_checks.append(refused(kind, lambda: graph(fake)))
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks, 'structured_tamper_refusals': len(checks),
        'transitive_source_graph': reopened, 'transitive_refusals': len(graph_checks), 'graph_checks': graph_checks,
        'FND_source_changed': False, 'physical_validation': False, 'new_measurements': 0}
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print({'status': 'PASS', 'artifacts': len(artifacts), 'generic_refusals': len(checks), 'transitive_refusals': len(graph_checks)})


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    globals()[a.mode](a.check)
