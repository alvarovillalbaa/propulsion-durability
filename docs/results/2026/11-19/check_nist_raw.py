"""Complete-report refusals and portable source-consistency envelopes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys
from analyze_nist_raw import OUT, OWNER, STAGE, PARENT, run, record, FREEZE, ACQUISITION, STUDY, AUDIT

def save(name, value, check):
    if check: assert (OUT/name).read_bytes() == record.encoded(value), name
    else: record.write(OUT/name, value)

def negative(check):
    run.checked(FREEZE); report = record.load(STAGE/'results/study.json'); checks = []
    def variant(name, change):
        forged = deepcopy(report); change(forged)
        try: run.verify(forged, FREEZE, ACQUISITION, STUDY)
        except ValueError as exc: checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else: raise AssertionError('forged source reconciliation accepted:'+name)
    variant('freeze_forged', lambda r: r.__setitem__('freeze_sha256', '0'*64))
    variant('source_view_forged', lambda r: r.__setitem__('acquisition_sha256', '0'*64))
    variant('prior_statistics_rebound', lambda r: r.__setitem__('prior_study_sha256', '0'*64))
    variant('physical_identity_promoted', lambda r: r.__setitem__('physical_unit_identity_recovered', True))
    variant('IID_promoted', lambda r: r.__setitem__('IID_sampling_verified', True))
    variant('rounding_or_censoring_promoted', lambda r: r.__setitem__('censoring_or_rounding_mechanism_verified', True))
    variant('component_life_promoted', lambda r: r.__setitem__('qualified_material_or_component_life', True))
    variant('new_records_invented', lambda r: r.__setitem__('new_source_observations', 101))
    variant('raw_value_changed', lambda r: r['reconciliation']['raw_values_thousand_cycles'].__setitem__(0, 1))
    variant('repeated_occurrence_removed', lambda r: r['reconciliation']['locator_links'][-1]['raw_candidate_positions'].clear())
    variant('matching_count_collapsed', lambda r: r['reconciliation'].__setitem__('compatible_numeric_bijections', 1))
    variant('file_spelling_repaired', lambda r: r['reconciliation'].__setitem__('raw_internal_DAT_literals', ['BIRNSAUN.DAT']))
    assert 'reconcile' not in sys.modules
    save('nist-raw-negative-reports.json', {'status': 'PASS', 'complete_report_corruptions_refused': len(checks), 'checks': checks,
        'source_sha256': record.sha(Path(__file__)), 'primary_parser_imported': False, 'new_statistical_fit': False}, check)
    print({'status': 'PASS', 'complete_report_corruptions_refused': len(checks)})

def contracts(check):
    run.checked(FREEZE); sys.path.insert(0, str(OWNER.parent/'research-contracts/src')); from research_contracts import validate, verify_payloads
    view = record.load(STAGE/'results/acquisition.json'); report = record.load(STAGE/'results/study.json'); r = report['reconciliation']; envelopes = []; controls = []; artifacts = {}
    limitations = ['Same101printed NISTcurated rupture-life entries already exposed in the prior study;raw/background HTTPbodies are provenance recovery,not new specimens,samples,physical experiments or independent confirmation.',
        'Original source acquisition and first MIMEgate refusal remain. The retained data response has no Content-Type;corrective explicit ASCIItyping is not a publisher-supplied header. Exact bodies reused without copy/refetch.',
        'Every occurrence is retained. Equal-value raw candidates are numeric locator relations,not physical specimen identities;64numeric pairings do not supply probabilities,independence or chronology.',
        'Raw/header/web/old values and1000cycles conversion agree,but original article,minimum stress/R,temperature,frequency,lot,rounding,censoring and representative IIDsampling remain unverified.',
        'Old source-card flags,failed requests,freezes,fits,quantiles,tail-support limits and synthetic predictor outcomes remain immutable. No new lifetime fit,empirical confidence,qualified material/component life,maintenance action or operating authority.',
        'Factual local NIST/SEMATECH source analysis and original-study attribution;no blanket third-party republication license or cryptographic physical authenticity inferred. FNDvalidates structure/raw integrity,not physics.']
    items = [('parent-freeze', PARENT/'freeze.json'), ('freeze', STAGE/'freeze.json'), ('acquisition', STAGE/'results/acquisition.json'), ('study', STAGE/'results/study.json'),
        ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'nist-raw-analysis.json')]+[('raw-'+row['id'], OWNER/row['body']['owner_path']) for row in view['rows']]
    for role, path in items:
        name = 'nist-raw-'+role+'.artifact.json'; created = record.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-05:NISTraw:1.0.1:'+role, 'artifact_type': 'NISTSource'+role.title(), 'project_id': 'AE-05', 'producer_version': 'sha256:'+FREEZE,
            'evidence_class': 'measured' if role.startswith('raw-') else 'derived', 'payload_path': str(path.relative_to(OWNER)), 'payload_sha256': record.sha(path),
            'payload_schema': 'ae05/nist-raw-reconciliation/'+role+'/1.0.1', 'units': {'printed_lifetime': '1000 cycles', 'lifetime': 'cycles', 'reported_maximum_stress': 'psi'},
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE, 'source_refs': ['urn:sha256:'+p for p in (FREEZE, ACQUISITION, STUDY, AUDIT)],
                'parent_artifact_ids': [] if role == 'parent-freeze' else ['AE-05:NISTraw:1.0.1:parent-freeze']}, 'limitations': limitations}
        assert not validate(obj, 'artifact', root=OWNER), validate(obj, 'artifact', root=OWNER)
        assert not verify_payloads(obj, root=OWNER); save(name, obj, check); artifacts[role] = obj; envelopes.append({'kind': 'artifact', 'role': role, 'path': name, 'sha256': record.sha(OUT/name)})
        for field, value in [('payload_sha256', '0'*64), ('payload_path', '../escape'), ('schema_version', '99')]:
            forged = deepcopy(obj); forged[field] = value; errors = validate(forged, 'artifact', root=OWNER)+verify_payloads(forged, root=OWNER); assert errors
            controls.append({'role': role, 'mutation': field, 'rejected': True, 'errors': errors})
    for source in view['rows']:
        key = source['id']; artifact = artifacts['raw-'+key]; name = 'nist-raw-'+key+'.dataset.json'
        ids = ['nist-raw-position-'+str(i).zfill(3) for i in range(1, 102)] if key == 'data' else [link['old_source_entry_id'] for link in r['locator_links']]
        obj = {'schema_version': '0.1.0', 'dataset_id': 'AE-05:NISTraw:1.0.1:'+key, 'project_id': 'AE-05',
            'payload': {'artifact_id': artifact['artifact_id'], 'sha256': artifact['payload_sha256'], 'hash_scope': 'payload', 'locator': artifact['payload_path']},
            'source_url': source['url'], 'source_version': 'NISTcurated101-entry representation;raw SHA256 '+source['body']['sha256'], 'accessed_on': source['recorded_at'][:10],
            'evidence_class': 'measured', 'rights': {'status': 'unresolved', 'basis': 'Factual local NIST/SEMATECH curation analysis with Birnbaum/Saunders attribution;no blanket third-party republication license established.', 'allowed_uses': [], 'redistribution': 'requires_review'},
            'sensitivity': 'public_nonpersonal', 'row_count': 101, 'splits': [{'name': 'exposed-reconciliation', 'record_ids': ids}],
            'split_policy': {'grouping_key': 'Raw position or HTMLrow/column locator,not physical specimen ID;both representations contain the same101entries',
                'time_policy': 'Printed positions and row-major layout are not chronology or a prospective temporal split',
                'deduplication_policy': 'Repeated values remain separate occurrences with all candidate matches;no arbitrary physical identity or deduplication',
                'holdout_access_policy': 'All101values previously exposed;no new observations,independent replication or untouched holdout'},
            'parent_dataset_ids': [], 'limitations': limitations}
        assert not validate(obj, 'dataset', root=OWNER), validate(obj, 'dataset', root=OWNER)
        assert not verify_payloads(obj, root=OWNER); save(name, obj, check); envelopes.append({'kind': 'dataset', 'role': key, 'path': name, 'sha256': record.sha(OUT/name)})
        for mutation in ('payload_hash', 'rights_enum', 'schema_version'):
            forged = deepcopy(obj)
            if mutation == 'payload_hash': forged['payload']['sha256'] = '0'*64
            elif mutation == 'rights_enum': forged['rights']['status'] = 'verified'
            else: forged['schema_version'] = '99'
            errors = validate(forged, 'dataset', root=OWNER)+verify_payloads(forged, root=OWNER); assert errors; controls.append({'role': key, 'mutation': mutation, 'rejected': True, 'errors': errors})
    save('nist-raw-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls), 'checks': controls,
        'representation_locator_identifiers': 202, 'underlying_printed_entries': 101, 'new_observations': 0, 'FND_source_changed': False, 'physical_validation': False}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('negative', 'contracts')); p.add_argument('--check', action='store_true'); a = p.parse_args()
    if a.mode == 'negative': negative(a.check)
    else: contracts(a.check)
