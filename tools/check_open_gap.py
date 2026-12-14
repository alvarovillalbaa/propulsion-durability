"""Complete-report scientific refusals and transitive FND byte interchange."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/open-gap-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import audit
import record
from analyze_open_gap import pins, analyze, UNITS

def refused(label, call):
    try:
        call()
    except (AssertionError, ValueError, KeyError, IndexError, TypeError, StopIteration) as e:
        return {'case': label, 'rejected': True, 'structured_errors': [{'code': 'Open_gap_certificate_refused', 'message': str(e)}]}
    raise AssertionError('forgery admitted: '+label)

def negative(check=False):
    scientific = pins()
    p = record.checked(scientific['freeze.json'])
    d = record.load(STAGE/'results/study.json')
    assert audit.verify(d, p) == record.load(STAGE/'results/audit.json')
    def coherent_margin(x):
        r = x['cases'][0]['nonattainment_certificate']
        v = str(record.F(r['opposite_slack_lower_bound_mm'])+1)
        r['opposite_slack_lower_bound_mm'] = r['search']['attempts'][-1]['margin_mm'] = v
    mutations = [
        ('wrong-status', lambda x: x.update(status='QUALIFIED')),
        ('wrong-version', lambda x: x.update(version='main')),
        ('physical-promotion', lambda x: x.update(limits=['physical validation passed'])),
        ('integer-clock-promotion', lambda x: x.update(timing_class='integer measured event times')),
        ('missing-case', lambda x: x['cases'].pop()),
        ('missing-absent-slot', lambda x: x['slot_ledger'].pop()),
        ('source-hash-forgery', lambda x: x['source_manifest'][0].update(raw_sha256='0'*64)),
        ('false-smaller-infimum', lambda x: x['cases'][0].update(infimum_mm='0')),
        ('false-attainment', lambda x: x['cases'][0].update(attained=True)),
        ('single-primal-endpoint-instead-of-proof', lambda x: x['cases'][0].update(nonattainment_certificate={})),
        ('coherently-larger-obstruction-margin', coherent_margin),
        ('missing-equality-combination', lambda x: x['cases'][0]['nonattainment_certificate'].update(equality_weights={})),
        ('negative-variable-weight', lambda x: x['cases'][0]['nonattainment_certificate'].update(nonnegative_variable_weights={'E': '-1'})),
        ('forged-opposite-row', lambda x: x['cases'][0]['nonattainment_certificate']['opposite'].update(bound='0')),
        ('missing-strict-profile', lambda x: x['cases'][0]['profiles'].pop()),
        ('zero-epsilon-as-open', lambda x: x['cases'][0]['profiles'][2].update(epsilon='0')),
        ('forged-seed-origin', lambda x: x['cases'][0]['profiles'][1]['primal_vector'].update(z0='0')),
        ('forged-prediction-stream', lambda x: x['cases'][0]['profiles'][2]['witness'].update(prediction_stream_sha256='0'*64)),
        ('endpoint-as-interior', lambda x: x['cases'][0]['profiles'][2]['witness']['bridges'][0].update(chosen_switch_N=str(x['cases'][0]['profiles'][2]['witness']['bridges'][0]['gap_lower_N']))),
        ('physical-event-promotion', lambda x: x['cases'][0]['profiles'][2]['witness']['bridges'][0].update(physical_switch_identified=True)),
        ('wrong-excess-allowance', lambda x: x['cases'][0]['profiles'][2].update(excess_over_infimum_mm='0')),
        ('dropped-global-density-theorem', lambda x: x['density_theorem'].update(all_positive_epsilon=False))]
    checks = []
    for label, mutate in mutations:
        print('checking '+label, flush=True)
        fake = copy.deepcopy(d)
        mutate(fake)
        checks.append(refused(label, lambda: audit.verify(fake, p)))
    result = {'status': 'PASS', 'complete_report_refusals': len(checks), 'checks': checks,
              'positive_complete_audit': True, 'checker_sha256': record.sha(Path(__file__)),
              'study_sha256': scientific['results/study.json'], 'audit_sha256': scientific['results/audit.json']}
    path = OUT/'open-gap-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded({'status': 'PASS', 'complete_report_refusals': len(checks)}).decode(), end='')

def graph(cat):
    summary, _, expected = analyze()
    assert cat == expected
    for item in cat['raw_source_files']:
        assert record.sha(OWNER/item['path']) == item['sha256']
    for n, h in cat['accepted_parent_pins'].items():
        assert record.sha(record.PARENT/n) == h
    assert len(cat['prediction_streams']) == 28
    return {'raw_source_files_reopened': 2, 'accepted_parent_bindings_reopened': 3,
            'complete_prediction_stream_links': 28, 'source_predictions_regenerated_by_graph': False}

def contracts(check=False):
    from research_contracts import validate, verify_payloads
    scientific = pins()
    path = OUT/'open-gap-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    catalogue = record.load(OUT/'open-gap-lineage.json')
    reopened = graph(catalogue)
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != UNITS:
            found.append({'code': 'Open_gap_units_refused', 'path': 'units'})
        return found
    prefix = 'successors/open-gap-v1/'
    payloads = [('freeze', prefix+'freeze.json'), ('source-binding', prefix+'source-binding.json'),
                ('study', prefix+'results/study.json'), ('audit', prefix+'results/audit.json'),
                ('analysis', 'docs/results/2026/11-21/open-gap-analysis.json'), ('lineage', 'docs/results/2026/11-21/open-gap-lineage.json')]
    artifacts, checks = [], []
    for label, payload in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:open-gap:1.0.0:'+label, 'project_id': 'AE-05',
               'artifact_type': 'ConditionalOpenGapInfimumCertificate', 'producer_version': 'sha256:'+scientific['freeze.json'],
               'payload_schema': 'ae05/open-gap/'+label+'/1.0.0', 'payload_path': payload,
               'payload_sha256': record.sha(OWNER/payload), 'units': dict(UNITS), 'evidence_class': 'derived',
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+scientific['freeze.json'],
                              'source_refs': ['urn:sha256:'+scientific['freeze.json']], 'parent_artifact_ids': []},
               'limitations': ['Exact conditional open-gap geometry, not physical validation, measured event times, material law, causal lifetime prediction or operating authority.',
                               'All16777rows/100662cells/46blocks/52slots/six absences retained. Four cases reuse two source repetitions, not independent specimens.',
                               'All four open infima equal the old closed minima and are not attained. Arbitrary positive accuracy follows from convex mixing; the finite epsilon grid is illustrative.',
                               'Independent real gaps do not impose older integer joint-duration constraints. Seed ranks/origins are authored mathematical witnesses.',
                               'Auditor reuses pinned lexical source and constraint readers; new primary RREF is excluded. Shared Fraction/source/IO/theory is not a formal proof checker or human review.',
                               'Old strict3.11native failure remains unretired. No new measurement, environment, source export, fresh installation, native admission, recovered-laptop merge or publication. FND validates structure/bytes, not scientific truth.']}
        assert not errors(obj), errors(obj)
        target = OUT/('open-gap-'+label+'.artifact.json')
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
                fake['units']['allowance'] = 'V'
            found = errors(fake)
            assert found
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    graph_checks = []
    for kind in ['missing-source', 'forged-parent-pin', 'missing-prediction-stream']:
        fake = copy.deepcopy(catalogue)
        if kind == 'missing-source':
            fake['raw_source_files'].pop()
        elif kind == 'forged-parent-pin':
            fake['accepted_parent_pins']['results/study.json'] = '0'*64
        else:
            fake['prediction_streams'].pop()
        graph_checks.append(refused(kind, lambda: graph(fake)))
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
              'structured_tamper_refusals': len(checks), 'transitive_source_graph': reopened,
              'transitive_refusals': len(graph_checks), 'graph_checks': graph_checks,
              'FND_source_changed': False, 'physical_validation': False, 'new_measurements': 0}
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'generic_refusals': len(checks), 'transitive_refusals': len(graph_checks)}).decode(), end='')

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
